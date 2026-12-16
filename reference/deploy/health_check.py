#!/usr/bin/env python3
"""Health check for the lead engine. Sends one alert line when something needs a person.

  python3 deploy/health_check.py            # every 30 minutes: stale heartbeats, kill switch left on
  python3 deploy/health_check.py --daily    # once a day: error counts in logs, budget use, verifier balance

Checks:
- a heartbeat file older than its limit (a job stopped running or keeps failing before its end);
- a kill switch file that has been on for more than 24 hours (someone forgot to remove it);
- "Traceback" or "HTTP 4xx/5xx" counts in each log that rose since yesterday (a silent failure);
- month spend above 80% of the monthly cap;
- the MillionVerifier balance under a floor.
The alert holds counts and job names only: no lead names, no addresses, no keys.
"""
import argparse
import datetime as dt
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common as C  # noqa: E402

LIMIT_HOURS = {"lead_engine": 6, "registers": 26, "ats_boards": 26, "funding_feeds": 26, "exa_source": 26}
MV_FLOOR = 2000


def stale_heartbeats():
    out = []
    now = dt.datetime.now(dt.timezone.utc)
    for job, hours in LIMIT_HOURS.items():
        p = os.path.join(C.STATE, "heartbeat", f"{job}.ok")
        if not os.path.exists(p):
            out.append(f"{job}: no heartbeat yet")
            continue
        age = now - dt.datetime.fromtimestamp(os.path.getmtime(p), dt.timezone.utc)
        if age > dt.timedelta(hours=hours):
            out.append(f"{job}: last good run {age.total_seconds() / 3600:.0f}h ago")
    return out


def kill_switches():
    out = []
    for p in glob.glob(os.path.join(C.DATA, "*.off")):
        age_h = (dt.datetime.now().timestamp() - os.path.getmtime(p)) / 3600
        if age_h > 24:
            out.append(f"{os.path.basename(p)} on for {age_h:.0f}h")
    return out


def log_errors():
    state_p = os.path.join(C.STATE, "health_log_counts.json")
    prev = C.read_json(state_p, {})
    now, out = {}, []
    for p in glob.glob(os.path.join(C.HOME, "logs", "*.log")):
        try:
            with open(p, encoding="utf-8", errors="replace") as f:
                text = f.read()
        except OSError:
            continue
        n = len(re.findall(r"Traceback|HTTP [45]\d\d", text))
        name = os.path.basename(p)
        now[name] = n
        if n > prev.get(name, 0):
            out.append(f"{name}: {n - prev.get(name, 0)} new errors")
    C.write_json(state_p, now)
    return out


def budget_and_balance(cfg):
    out = []
    b = C.Budget(cfg).summary()
    if b["month_cap_usd"] and b["month_usd"] > 0.8 * b["month_cap_usd"]:
        out.append(f"spend ${b['month_usd']:.2f} of ${b['month_cap_usd']:.0f} this month")
    try:
        from verify import mv_credits
        credits = mv_credits()
        if isinstance(credits, (int, float)) and credits < MV_FLOOR:
            out.append(f"MillionVerifier balance {credits} (floor {MV_FLOOR})")
    except C.HttpError as e:
        out.append(f"MillionVerifier balance check failed: HTTP {e.status}")
    return out


def main():
    C.load_dotenv()
    p = argparse.ArgumentParser()
    p.add_argument("--daily", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()
    issues = stale_heartbeats() + kill_switches()
    if a.daily:
        cfg = C.read_json(os.path.join(C.HOME, "config.json"), {})
        issues += log_errors() + budget_and_balance(cfg)
    if issues:
        C.alert("Lead engine health: " + "; ".join(issues), dry=a.dry_run)
    else:
        print("[health] ok")


if __name__ == "__main__":
    main()
