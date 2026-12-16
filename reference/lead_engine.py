#!/usr/bin/env python3
"""Lead engine skeleton: queue of signal companies in, verified leads with their source and signal out.

  python3 lead_engine.py status
  python3 lead_engine.py run --dry-run --max 20            # no paid call, no verifier charge, no file written
  python3 lead_engine.py run --max 50                      # free steps, then paid finders if enabled in config
  python3 lead_engine.py run --max 50 --upload             # also add kept leads to the sequencer campaign

Flow per company (cheapest checks first, spend last):
  kill switch -> expiry -> exclusions (domain, company) -> cooldown -> size band -> fit check
  -> people (Apollo free search, team pages, registers) -> size-band pick -> person exclusions
  -> email waterfall (published, proven pattern, guesses + MillionVerifier, paid finders) -> keep rule
  -> email exclusions -> dedupe -> CSV (and optional upload)

Config: config.json (copy config.example.json). Keys: .env (copy .env.example). State: state/ (mode 700).
Kill switch: `touch data/lead_engine.off` (or data/all.off). Remove the file to resume.
"""
import argparse
import csv
import datetime as dt
import os
import sys
import urllib.parse

import common as C
import finders as F
import people as P
from exclusions import Exclusions
from sources import PRIORITY, QUEUE
from verify import Verifier
from waterfall import Waterfall

SEEN = os.path.join(C.STATE, "seen.json")     # domain -> {"date", "result"}
FIELDS = ["company", "domain", "first_name", "last_name", "title", "email", "email_source", "verify_result",
          "verified_at", "lane", "signal_kind", "signal_detail", "signal_date", "signal_url", "employees",
          "opening_line", "segment"]


def load_cfg(path):
    cfg = C.read_json(path, None)
    if cfg is None:
        example = os.path.join(C.HERE, "config.example.json")
        print(f"[engine] {path} not found: using {example}")
        cfg = C.read_json(example, {})
    return cfg


# ---------------------------------------------------------------- fit check

def fit_check(cand, cfg):
    """Free fit check before any spend. Returns (fit, reason).

    The reference version is a keyword rule on the signal detail and the homepage title. TODO: replace with a model
    call that reads the homepage text and answers JSON {"fit": true|false, "reason": "..."} against
    cfg["icp"]["description"]. Rules for that call:
    - an empty or unparseable answer is an error, never a "no";
    - the model judges fit only; it writes no facts into copy;
    - cache the answer per domain for cooldown_days."""
    icp = cfg.get("icp", {})
    must = [w.lower() for w in icp.get("fit_keywords", [])]
    block = [w.lower() for w in icp.get("not_fit_keywords", [])]
    text = " ".join(str(cand.get(k, "")) for k in ("company", "detail", "description")).lower()
    if any(b in text for b in block):
        return False, "not-fit keyword"
    if not must:
        return True, "no keyword rule set"
    if any(m in text for m in must):
        return True, "fit keyword"
    try:
        html = C.fetch_public_page(cand["domain"], timeout=10).lower()
    except C.HttpError:
        return False, "homepage unreachable"
    if any(b in html for b in block):
        return False, "not-fit keyword on homepage"
    return (True, "fit keyword on homepage") if any(m in html for m in must) else (False, "no fit keyword")


def opening_line(cand):
    """One factual line from the signal record. Nothing here comes from a model."""
    kind, detail = cand.get("kind"), cand.get("detail", "")
    if kind in ("licence", "fundraise", "hiring", "event", "tech_change") and detail:
        return f"Saw that {cand.get('company', 'your team')} {detail}."
    return ""


# ---------------------------------------------------------------- run

def read_queue(cfg):
    rows = C.read_jsonl(QUEUE)
    today = C.today().isoformat()
    live = [r for r in rows if (r.get("expires") or "9999") >= today and r.get("domain")]
    live.sort(key=lambda r: (PRIORITY.get(r.get("kind"), 9), r.get("date", "")), reverse=False)
    out, seen = [], set()
    for r in live:                                   # one row per domain, best priority first
        if r["domain"] in seen:
            continue
        seen.add(r["domain"])
        out.append(r)
    return out


def run(args):
    if C.killed("lead_engine"):
        print("[engine] kill switch on (data/lead_engine.off): nothing runs")
        return 0
    C.ensure_dirs()
    cfg = load_cfg(args.config)
    if args.paid is not None:
        cfg.setdefault("waterfall", {})["paid_enabled"] = args.paid
    budget = C.Budget(cfg)
    verifier = Verifier(cfg, budget, dry=args.dry_run)
    wf = Waterfall(cfg, verifier, budget, dry=args.dry_run)
    ex = Exclusions(cfg)
    seen = C.read_json(SEEN, {})
    icp = cfg.get("icp", {})
    size_min, size_max = int(icp.get("size_min", 8)), int(icp.get("size_max", 500))
    bands = cfg.get("people", {}).get("bands", [])
    recheck = int(cfg.get("cooldown_days", 90))
    stats, leads = {}, []

    def count(k):
        stats[k] = stats.get(k, 0) + 1

    queue = read_queue(cfg)
    for cand in queue[: args.max]:
        d = cand["domain"]
        prev = seen.get(d)
        if prev and (C.today() - dt.date.fromisoformat(prev["date"])).days < recheck:
            count("seen inside cooldown")
            continue
        why = ex.domain(d) or ex.company(cand.get("company", ""), cand.get("description", ""))
        if why:
            count(f"excluded: {why}")
            seen[d] = {"date": C.today().isoformat(), "result": f"excluded: {why}"}
            continue
        n_staff = cand.get("employees")
        if isinstance(n_staff, int) and not (size_min <= n_staff <= size_max):
            count("outside size band")
            seen[d] = {"date": C.today().isoformat(), "result": "outside size band"}
            continue
        fit, reason = fit_check(cand, cfg)
        if not fit:
            count(f"not fit: {reason}")
            seen[d] = {"date": C.today().isoformat(), "result": f"not fit: {reason}"}
            continue

        ppl = P.merge_names(P.apollo_free_people(d), P.team_page_people(d) if not args.dry_run else [])
        picked = P.pick_people(ppl, n_staff if isinstance(n_staff, int) else 50, bands)
        if not picked:
            count("no named buyer")
            seen[d] = {"date": C.today().isoformat(), "result": "no named buyer"}
            continue

        found = 0
        for person in picked:
            full = f"{person.get('first_name', '')} {person.get('last_name', '')}".strip()
            if ex.person(full, person.get("title", "")):
                count("person excluded")
                continue
            hit = wf.find(person, d)
            if not hit:
                count("no verified email")
                continue
            if hit["verify_result"] == "dry":
                count("dry: would verify")
                continue
            if ex.email(hit["email"]):
                count("email excluded")
                continue
            found += 1
            leads.append({
                "company": cand.get("company", ""), "domain": d,
                "first_name": person.get("first_name", ""), "last_name": person.get("last_name", ""),
                "title": person.get("title", ""), "email": hit["email"], "email_source": hit["email_source"],
                "verify_result": hit["verify_result"], "verified_at": C.today().isoformat(), "lane": hit["lane"],
                "signal_kind": cand.get("kind", ""), "signal_detail": cand.get("detail", ""),
                "signal_date": cand.get("date", ""), "signal_url": cand.get("source_url", ""),
                "employees": n_staff or "", "opening_line": opening_line(cand),
                "segment": cfg.get("icp", {}).get("segment", ""),
            })
        count("company with a lead" if found else "company with 0 leads")
        seen[d] = {"date": C.today().isoformat(), "result": f"{found} leads"}

    # dedupe by email, then write
    uniq = {}
    for r in leads:
        uniq.setdefault(r["email"], r)
    leads = list(uniq.values())
    wf.save()
    out = ""
    if not args.dry_run:
        C.write_json(SEEN, seen)
        if leads:
            out = os.path.join(C.OUT, f"leads-{C.today().isoformat()}.csv")
            new = not os.path.exists(out)
            with open(out, "a", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=FIELDS)
                if new:
                    w.writeheader()
                w.writerows(leads)
            os.chmod(out, 0o600)
        if args.upload and leads:
            upload(leads, cfg, ex)
        C.heartbeat("lead_engine")
    print({"queue": len(queue), "leads": len(leads), "stats": stats, "waterfall": wf.stats,
           "verify": verifier.stats, "budget": budget.summary(), "out": out or "(none)"})
    return 0


# ---------------------------------------------------------------- sequencer upload (Smartlead example)

def upload(leads, cfg, ex):
    """Add kept leads to a Smartlead campaign. Main-lane rows go to the main campaign, catch-all rows to their own
    campaign. Endpoint per the Smartlead API docs (check them before first use):
    POST https://server.smartlead.ai/api/v1/campaigns/{campaign_id}/leads with the key as a query parameter.
    The settings below keep the sequencer's own block list, unsubscribe list and cross-campaign dedupe on."""
    key = C.env("SMARTLEAD_API_KEY")
    seq = cfg.get("sequencer", {})
    if not key:
        print("[upload] SMARTLEAD_API_KEY missing: nothing uploaded")
        return
    for lane, cid in (("main", seq.get("campaign_id")), ("catch_all", seq.get("catch_all_campaign_id"))):
        rows = [r for r in leads if r["lane"] == lane]
        if not rows or not cid:
            continue
        for i in range(0, len(rows), 100):                    # the API takes up to 100 leads a call
            batch = rows[i:i + 100]
            body = {"lead_list": [{"email": r["email"], "first_name": r["first_name"], "last_name": r["last_name"],
                                   "company_name": r["company"], "website": r["domain"],
                                   "custom_fields": {"opening_line": r["opening_line"], "segment": r["segment"],
                                                     "email_source": r["email_source"]}} for r in batch],
                    "settings": {"ignore_global_block_list": False, "ignore_unsubscribe_list": False,
                                 "ignore_duplicate_leads_in_other_campaign": False}}
            # Smartlead's API accepts the key only as the api_key query parameter. Keep it out of logs:
            # HttpError text passes through redact(), and this URL is never printed.
            q = "?" + urllib.parse.urlencode({"api_key": key})
            try:
                C.post_json(f"https://server.smartlead.ai/api/v1/campaigns/{int(cid)}/leads{q}", body, timeout=60)
                for r in batch:
                    ex.mark_contacted(r["domain"])
                print(f"[upload] {len(batch)} leads to the {lane} campaign")
            except C.HttpError as e:
                print(f"[upload] failed: {e}")
                C.alert(f"Lead upload failed for the {lane} campaign: HTTP {e.status}")
                return


# ---------------------------------------------------------------- status

def status(args):
    cfg = load_cfg(args.config)
    budget = C.Budget(cfg)
    q = C.read_jsonl(QUEUE)
    kinds = {}
    for r in q:
        kinds[r.get("kind", "?")] = kinds.get(r.get("kind", "?"), 0) + 1
    keys = {"MILLIONVERIFIER_API_KEY": C.env("MILLIONVERIFIER_API_KEY"), "APOLLO_API_KEY": C.env("APOLLO_API_KEY"),
            "EXA_API_KEY": C.env("EXA_API_KEY"), "SMARTLEAD_API_KEY": C.env("SMARTLEAD_API_KEY")}
    print({"kill_switch": C.killed("lead_engine"), "queue_rows": len(q), "queue_by_kind": kinds,
           "paid_steps_enabled": cfg.get("waterfall", {}).get("paid_enabled", False),
           "keys": {k: ("set" if v else "missing") for k, v in keys.items()}, "finder_keys": F.key_status(),
           "budget": budget.summary()})


def main():
    C.load_dotenv()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--dry-run", action="store_true")
    r.add_argument("--max", type=int, default=20, help="companies per run")
    r.add_argument("--upload", action="store_true", help="add kept leads to the sequencer")
    r.add_argument("--paid", dest="paid", action="store_true", default=None, help="force paid finders on")
    r.add_argument("--free-only", dest="paid", action="store_false", help="force paid finders off")
    r.add_argument("--config", default=os.path.join(C.HOME, "config.json"))
    s = sub.add_parser("status")
    s.add_argument("--config", default=os.path.join(C.HOME, "config.json"))
    a = p.parse_args()
    if a.cmd == "run" and a.dry_run and a.upload:
        sys.exit("--dry-run and --upload together make no sense")
    return run(a) if a.cmd == "run" else status(a)


if __name__ == "__main__":
    sys.exit(main())
