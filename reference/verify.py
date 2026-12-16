#!/usr/bin/env python3
"""Email verification for the lead engine: MillionVerifier first, OmniVerifier as the fallback, a ledger that
reuses recent results, and the keep rule.

  python3 verify.py credits                              # MillionVerifier balance (no charge)
  python3 verify.py file leads.csv --column email --dry-run
  python3 verify.py file leads.csv --column email --max-checks 500

Results (MillionVerifier "result" field): ok, catch_all, unknown, invalid, disposable, error.
MillionVerifier does not charge for unknown results or for unresolved catch-all results (vendor pricing page,
read 25 Oct 2026; check the page before you rely on it).

The keep rule:
- keep "ok";
- keep "catch_all" only when the address sits on the domain's proven pattern, or a finder said it was verified
  and a catch-all checker agreed; send kept catch-alls in their own campaign;
- drop everything else.
"""
import argparse
import csv
import datetime as dt
import os
import sys
import urllib.parse

import common as C

MV_URL = "https://api.millionverifier.com/api/v3/"
OMNI_URL = "https://api.omniverifier.com/v1/validate/email/check"
LEDGER = os.path.join(C.STATE, "verify_ledger.json")
MV_PRICE = 0.0039      # USD per check: $39 per 10,000 (read 25 Oct 2026; check the vendor page)
OMNI_PRICE = 0.0031    # USD per check: $31 per 10,000 (read 25 Oct 2026; check the vendor page)
RESULTS = ("ok", "catch_all", "unknown", "invalid", "disposable", "error")


def keep(result, on_proven_pattern=False, finder_verified=False, catch_all_check=None):
    """The keep rule. Returns (keep, lane): lane is "main" for ok rows and "catch_all" for kept catch-alls."""
    if result == "ok":
        return True, "main"
    if result == "catch_all":
        if catch_all_check == "deliverable":
            return True, "catch_all"
        if on_proven_pattern:
            return True, "catch_all"
        # A paid finder's own "verified" flag is the positive signal here (the documented keep rule).
        # A catch-all check that says undeliverable or unknown overrides it.
        if finder_verified and catch_all_check in (None, "deliverable"):
            return True, "catch_all"
    return False, ""


class Verifier:
    """Verify addresses under a budget, with a ledger keyed by a hash of the address.

    reuse_days: a result younger than this is reused with no charge. Re-verify anything older than 14 days
    before upload; data decays (one operator measured 7.3% of verified addresses failing the same verifier
    80 days later, n=4,803, Oct to Dec 2026)."""

    def __init__(self, cfg, budget, dry=False, ledger_path=LEDGER):
        v = cfg.get("verify", {})
        self.reuse_days = int(v.get("reuse_days", 14))
        self.budget = budget
        self.dry = dry
        self.ledger_path = ledger_path
        self.ledger = C.read_json(ledger_path, {})
        self.stats = {}
        self.mv_key = C.env("MILLIONVERIFIER_API_KEY")
        self.omni_key = C.env("OMNIVERIFIER_API_KEY")

    def _count(self, k):
        self.stats[k] = self.stats.get(k, 0) + 1

    def cached(self, email):
        row = self.ledger.get(C.email_hash(email))
        if not row:
            return None
        age = (C.today() - dt.date.fromisoformat(row["date"])).days
        return row["result"] if age <= self.reuse_days else None

    def _record(self, email, result, by):
        self.ledger[C.email_hash(email)] = {"result": result, "date": C.today().isoformat(), "by": by}
        if not self.dry:
            C.write_json(self.ledger_path, self.ledger)

    def check(self, email):
        """Returns one of RESULTS, or "dry" in a dry run, or "budget" when the daily cap is reached."""
        email = email.strip().lower()
        hit = self.cached(email)
        if hit:
            self._count(f"reused {hit}")
            return hit
        if self.dry:
            self._count("dry check")
            return "dry"
        res = self._millionverifier(email)
        if res in ("unknown", "error") and self.omni_key:
            res = self._omniverifier(email) or res
        if res not in ("budget",):
            self._record(email, res, "mv")
        self._count(f"checked {res}")
        return res

    def _millionverifier(self, email):
        if not self.mv_key:
            return "error"
        if not self.budget.ok("millionverifier", usd=MV_PRICE):
            return "budget"
        q = urllib.parse.urlencode({"api": self.mv_key, "email": email, "timeout": 10})
        try:
            r = C.get_json(f"{MV_URL}?{q}", timeout=40)
        except C.HttpError as e:
            print(f"[verify] millionverifier: {e}")
            return "error"
        res = (r.get("result") or "error").lower()
        charged = res not in ("unknown", "catch_all")   # see the module docstring
        self.budget.spend("millionverifier", usd=MV_PRICE if charged else 0.0)
        return res if res in RESULTS else "unknown"

    def _omniverifier(self, email):
        """Fallback for unknown answers. Read the docs for the full status list; this maps the common ones."""
        if not self.budget.ok("omniverifier", usd=OMNI_PRICE):
            return None
        try:
            r = C.post_json(OMNI_URL, {"email": email}, headers={"x-api-key": self.omni_key}, timeout=40)
        except C.HttpError as e:
            print(f"[verify] omniverifier: {e}")
            return None
        self.budget.spend("omniverifier", usd=OMNI_PRICE)
        st = str(r.get("status") or r.get("result") or "").lower()
        if st in ("valid", "deliverable", "ok"):
            return "ok"
        if "catch" in st:
            return "catch_all"
        if st in ("invalid", "undeliverable"):
            return "invalid"
        return "unknown"


def mv_credits():
    key = C.env("MILLIONVERIFIER_API_KEY")
    if not key:
        return "MILLIONVERIFIER_API_KEY missing"
    r = C.get_json(f"{MV_URL}credits?" + urllib.parse.urlencode({"api": key}), timeout=20)
    return r.get("credits")


def verify_file(path, column, cfg, max_checks, dry):
    budget = C.Budget(cfg)
    v = Verifier(cfg, budget, dry=dry)
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows or column not in rows[0]:
        sys.exit(f"no column {column!r} in {path}")
    checks = 0
    for r in rows:
        em = (r.get(column) or "").strip()
        if not em or "@" not in em:
            r["verify_result"] = "no address"
            continue
        if checks >= max_checks and v.cached(em) is None:
            r["verify_result"] = "not checked (max-checks)"
            continue
        if v.cached(em) is None:
            checks += 1
        res = v.check(em)
        r["verify_result"] = res
        r["verified_at"] = C.today().isoformat()
        k, lane = keep(res, on_proven_pattern=r.get("email_source") == "proven_pattern")
        r["keep"] = "yes" if k else "no"
        r["lane"] = lane
    out = path.rsplit(".", 1)[0] + (".dry" if dry else ".verified") + ".csv"
    if not dry:
        with open(out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        os.chmod(out, 0o600)
    print({"rows": len(rows), "checks": checks, "stats": v.stats, "out": out if not dry else "(dry run, no file)"})


def main():
    C.load_dotenv()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("credits")
    f = sub.add_parser("file")
    f.add_argument("path")
    f.add_argument("--column", default="email")
    f.add_argument("--max-checks", type=int, default=200)
    f.add_argument("--dry-run", action="store_true")
    f.add_argument("--config", default=os.path.join(C.HOME, "config.json"))
    a = p.parse_args()
    if a.cmd == "credits":
        print(mv_credits())
        return
    if C.killed("verify"):
        print("[verify] data/verify.off exists: stopped")
        return
    cfg = C.read_json(a.config, {}) or C.read_json(os.path.join(C.HERE, "config.example.json"), {})
    verify_file(a.path, a.column, cfg, a.max_checks, a.dry_run)


if __name__ == "__main__":
    main()
