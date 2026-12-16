"""Shared helpers for the lead engine reference code.

- Keys come from environment variables (or a local .env file that is never committed).
- HTTP calls have a timeout, retry 429 answers, and retry 5xx answers on GET only. A POST is not retried on a
  5xx, because the vendor may already have charged for it.
- Every printed error has key values removed.
- State files are written atomically with mode 600.
- A kill switch file stops a job before it spends anything.
- A budget guard caps calls and dollars per vendor per day, and dollars per month in total.
"""
import datetime as dt
import hashlib
import http.client as httpclient
import ipaddress
import json
import os
import re
import socket
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.environ.get("LEAD_ENGINE_HOME", HERE)
STATE = os.path.join(HOME, "state")
DATA = os.path.join(HOME, "data")
OUT = os.path.join(HOME, "out")
USER_AGENT = os.environ.get("LEAD_ENGINE_USER_AGENT", "lead-engine/1.0 (set LEAD_ENGINE_USER_AGENT)")


# ---------------------------------------------------------------- keys

def load_dotenv(path=None):
    """Read KEY=VALUE lines from a .env file into os.environ. Existing variables win. No quotes processing beyond
    stripping one pair of matching quotes."""
    path = path or os.path.join(HOME, ".env")
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            v = v.strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                v = v[1:-1]
            os.environ.setdefault(k.strip(), v)


def env(name):
    """The value of an environment variable, or None when it is missing or still a placeholder."""
    v = (os.environ.get(name) or "").strip()
    if not v or v.lower().startswith("your_") or v.lower() in ("changeme", "todo"):
        return None
    return v


SECRET_HINT = re.compile(r"(KEY|TOKEN|SECRET|PASSWORD|WEBHOOK)", re.I)


def redact(text):
    """Remove the value of every secret-looking environment variable from a string."""
    s = str(text)
    for k, v in os.environ.items():
        if v and len(v) >= 8 and SECRET_HINT.search(k):
            s = s.replace(v, "***")
    return s


# ---------------------------------------------------------------- HTTP

class HttpError(Exception):
    def __init__(self, status, body):
        super().__init__(f"HTTP {status}: {redact(body)[:300]}")
        self.status = status
        self.body = body


def http(method, url, body=None, headers=None, timeout=30, retries=2, raw=False):
    """One HTTP call. Returns parsed JSON (or text when raw=True). Raises HttpError on a final failure.
    Retries: 429 for every method; 502, 503, 504 and timeouts for GET only. Waits grow 2 s, 4 s, 8 s."""
    h = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    h.update(headers or {})
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        h.setdefault("Content-Type", "application/json")
    attempt = 0
    while True:
        req = urllib.request.Request(url, data=data, headers=h, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                payload = r.read()
                if raw:
                    return payload
                text = payload.decode("utf-8", "replace")
                return json.loads(text) if text.strip() else {}
        except urllib.error.HTTPError as e:
            status, text = e.code, e.read().decode("utf-8", "replace")
            retry = status == 429 or (method == "GET" and status in (502, 503, 504))
            if retry and attempt < retries:
                attempt += 1
                time.sleep(2 ** attempt)
                continue
            raise HttpError(status, text)
        except (urllib.error.URLError, TimeoutError) as e:
            if method == "GET" and attempt < retries:
                attempt += 1
                time.sleep(2 ** attempt)
                continue
            raise HttpError(0, str(e))


def get_json(url, headers=None, timeout=30):
    return http("GET", url, headers=headers, timeout=timeout)


def post_json(url, body, headers=None, timeout=30):
    return http("POST", url, body=body, headers=headers, timeout=timeout)


def get_text(url, headers=None, timeout=30, encoding="utf-8"):
    return http("GET", url, headers=headers, timeout=timeout, raw=True).decode(encoding, "replace")


# ---------------------------------------------------------------- fetching prospect sites (SSRF guard)

HOST_RE = re.compile(r"^(?=.{4,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")


def public_host(host):
    """True only for a syntactically valid public hostname whose every address is globally routable."""
    host = (host or "").strip().lower().rstrip(".")
    if not HOST_RE.match(host):
        return False
    try:
        infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
    except (socket.gaierror, UnicodeError):
        return False
    addrs = {i[4][0] for i in infos}
    return bool(addrs) and all(ipaddress.ip_address(a.split("%")[0]).is_global for a in addrs)


class _CheckedRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        u = urllib.parse.urlsplit(newurl)
        if u.scheme != "https" or not public_host(u.hostname):
            raise HttpError(code, "redirect to a non-public or non-https host refused")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class _PublicHTTPSConnection(httpclient.HTTPSConnection):
    """Checks the address the socket actually connected to, so a DNS answer that changes between the
    public_host() check and the connection (DNS rebinding) cannot reach a private address. The check runs
    before any request bytes are sent."""

    def connect(self):
        super().connect()
        peer = self.sock.getpeername()[0]
        if not ipaddress.ip_address(peer.split("%")[0]).is_global:
            self.close()
            raise OSError(f"connected to non-public address {peer}; refused")


class _PublicHTTPSHandler(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(_PublicHTTPSConnection, req, context=self._context)


def fetch_public_page(domain, timeout=10, max_bytes=200_000):
    """GET https://<domain>/ from a prospect list. Domains come from third-party data, so refuse private,
    loopback, link-local and reserved targets, and re-check every redirect. Returns text, or raises HttpError."""
    if not public_host(domain):
        raise HttpError(0, "not a public host")
    # No proxy handler: a proxy would hide the real peer address from the check.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _PublicHTTPSHandler, _CheckedRedirect)
    req = urllib.request.Request(f"https://{domain.strip().lower().rstrip('.')}/", headers={"User-Agent": USER_AGENT})
    try:
        with opener.open(req, timeout=timeout) as r:
            return r.read(max_bytes).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        raise HttpError(e.code, "")
    except (urllib.error.URLError, TimeoutError, ValueError, OSError) as e:
        raise HttpError(0, str(e))


# ---------------------------------------------------------------- state

def ensure_dirs():
    for d in (STATE, DATA, OUT):
        os.makedirs(d, mode=0o700, exist_ok=True)


def read_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def write_json(path, obj):
    """Atomic write: a temp file in the same folder, then os.replace. Mode 600, because state holds personal data."""
    os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".tmp-")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, sort_keys=True)
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)


def read_jsonl(path):
    rows = []
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        rows.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
    except FileNotFoundError:
        pass
    return rows


def append_jsonl(path, row):
    os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
    new = not os.path.exists(path)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, sort_keys=True) + "\n")
    if new:
        os.chmod(path, 0o600)


def email_hash(email):
    """The verify ledger stores a hash, so a copied state folder does not hand over a list of addresses."""
    return hashlib.sha256(email.strip().lower().encode()).hexdigest()[:32]


def today():
    return dt.date.today()


def domain_of(url_or_domain):
    """Bare registrable-looking host: lower case, no scheme, no path, no www."""
    s = (url_or_domain or "").strip().lower()
    if not s:
        return ""
    if "://" not in s:
        s = "http://" + s
    host = urllib.parse.urlparse(s).hostname or ""
    return host.removeprefix("www.")


# ---------------------------------------------------------------- kill switch and budget

def killed(job="lead_engine"):
    """True when data/<job>.off or data/all.off exists. Create the file with `touch` to stop the job."""
    return os.path.exists(os.path.join(DATA, f"{job}.off")) or os.path.exists(os.path.join(DATA, "all.off"))


class Budget:
    """Daily call caps and dollar caps per vendor, plus a monthly dollar cap across all vendors.

    config["budgets"] = {"daily_calls": {"millionverifier": 800, ...},
                         "daily_usd": {"exa": 0.25, ...},
                         "monthly_usd_total": 150}
    Usage is stored in state/budget.json by day and by month. A call is refused before it runs when it would pass
    a cap. Price every call at its worst case (for example max_records for a per-record vendor)."""

    def __init__(self, cfg, path=None):
        b = cfg.get("budgets", {})
        self.calls_cap = b.get("daily_calls", {})
        self.usd_cap = b.get("daily_usd", {})
        self.month_cap = float(b.get("monthly_usd_total", 0) or 0)
        self.path = path or os.path.join(STATE, "budget.json")
        self.st = read_json(self.path, {})
        self.day = today().isoformat()
        self.month = self.day[:7]
        self.st.setdefault("days", {}).setdefault(self.day, {})
        self.st.setdefault("months", {}).setdefault(self.month, 0.0)

    def used(self, vendor):
        return self.st["days"][self.day].get(vendor, {"calls": 0, "usd": 0.0})

    def ok(self, vendor, calls=1, usd=0.0):
        u = self.used(vendor)
        cap_calls = self.calls_cap.get(vendor)
        cap_usd = self.usd_cap.get(vendor)
        if cap_calls is not None and u["calls"] + calls > cap_calls:
            return False
        if cap_usd is not None and u["usd"] + usd > cap_usd + 1e-9:
            return False
        if self.month_cap and self.st["months"][self.month] + usd > self.month_cap + 1e-9:
            return False
        return True

    def spend(self, vendor, calls=1, usd=0.0):
        u = dict(self.used(vendor))
        u["calls"] = u["calls"] + calls
        u["usd"] = round(u["usd"] + usd, 6)
        self.st["days"][self.day][vendor] = u
        self.st["months"][self.month] = round(self.st["months"][self.month] + usd, 6)
        keep = sorted(self.st["days"])[-90:]
        self.st["days"] = {k: self.st["days"][k] for k in keep}
        write_json(self.path, self.st)

    def summary(self):
        return {"today": self.st["days"][self.day], "month_usd": self.st["months"][self.month],
                "month_cap_usd": self.month_cap}


# ---------------------------------------------------------------- alerts

def alert(text, dry=False):
    """Send one line to Telegram and/or Slack. With no channel set, or in a dry run, print it instead.
    Keep lead names and email addresses out of alerts: send counts."""
    text = redact(text)[:3500]
    sent = False
    if not dry:
        tok, chat = env("TELEGRAM_BOT_TOKEN"), env("TELEGRAM_CHAT_ID")
        if tok and chat:
            try:
                post_json(f"https://api.telegram.org/bot{tok}/sendMessage",
                          {"chat_id": chat, "text": text, "disable_web_page_preview": True}, timeout=15)
                sent = True
            except HttpError as e:
                print(f"[alert] telegram failed: {e}")
        hook = env("SLACK_WEBHOOK_URL")
        if hook:
            try:
                post_json(hook, {"text": text}, timeout=15)
                sent = True
            except HttpError as e:
                print(f"[alert] slack failed: {e}")
    if not sent:
        print(f"[alert] {text}")


def heartbeat(job):
    """Touch state/heartbeat/<job>.ok at the end of a good run. deploy/health_check.py alerts when it is stale."""
    p = os.path.join(STATE, "heartbeat", f"{job}.ok")
    os.makedirs(os.path.dirname(p), mode=0o700, exist_ok=True)
    with open(p, "w") as f:
        f.write(dt.datetime.now(dt.timezone.utc).isoformat())
