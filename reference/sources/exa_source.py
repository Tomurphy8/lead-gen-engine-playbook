#!/usr/bin/env python3
"""Exa company search: companies from a written ICP, lookalikes of your best customers, and recent funding.

  python3 -m sources.exa_source --dry-run           # prints each request and its estimated cost; no key needed
  python3 -m sources.exa_source                     # runs under the daily dollar cap

API (docs read 25 Oct 2026): POST https://api.exa.ai/search, header x-api-key.
- "category": "company" returns company pages with name, description, staff, HQ country and the latest round.
- Lookalikes: name the seed company in the query and exclude its domain.
- "category": "company" rejects startPublishedDate with HTTP 400. Filter on the latest-round date in the answer.
- Out of credits answers 402.

Price (vendor page, read 25 Oct 2026; check before use): $7 per 1,000 requests for up to 10 results, plus $1 per
1,000 extra results. A 25-result search costs about $0.022. Free tier: $10 a month. The cap below stops the job
before it passes the daily dollar limit.

Profiles live in config["sources"]["exa"]["profiles"]:
  {"name": "icp-orchestration", "query": "payment orchestration platforms for mid-market merchants", "n": 25}
  {"name": "lookalike-seed", "seed": "example.com", "seed_name": "Example Co", "n": 25}
"""
import argparse
import os

import common as C
from sources import enqueue

API = "https://api.exa.ai/search"


def est_cost(n):
    return 0.007 + max(0, n - 10) * 0.001


def build_requests(profiles):
    reqs = []
    for p in profiles:
        n = int(p.get("n", 25))
        if p.get("seed"):
            body = {"query": f"companies similar to {p.get('seed_name', p['seed'])} ({p['seed']}): same product "
                             f"category, same kind of customers", "type": "auto", "numResults": n,
                    "category": "company", "excludeDomains": [p["seed"]]}
            kind = "lookalike"
        else:
            body = {"query": p["query"], "type": "auto", "numResults": n, "category": "company"}
            kind = "category"
        reqs.append((p, kind, body))
    return reqs


def run(cfg, dry):
    exa = cfg.get("sources", {}).get("exa", {})
    reqs = build_requests(exa.get("profiles", []))
    budget = C.Budget(cfg)
    key = C.env("EXA_API_KEY")
    stats = {"requests": 0, "queued": 0, "usd": 0.0}
    for p, kind, body in reqs:
        cost = est_cost(body["numResults"])
        if dry or not key:
            print(f"   [dry] exa {kind} {p.get('name')}: ~${cost:.3f} {body['query'][:90]}")
            continue
        if not budget.ok("exa", usd=cost):
            print("   [exa] daily dollar cap reached")
            break
        try:
            r = C.post_json(API, body, headers={"x-api-key": key}, timeout=60)
        except C.HttpError as e:
            print(f"   [exa] {e}")
            if e.status == 402:
                C.alert("Exa answered 402 (out of credits). The Exa source stops until credits return.")
                break
            continue
        spent = float(((r.get("costDollars") or {}).get("total")) or cost)
        budget.spend("exa", usd=spent)
        stats["requests"] += 1
        stats["usd"] = round(stats["usd"] + spent, 4)
        for res in r.get("results", []):
            enqueue({"company": res.get("title", ""), "domain": res.get("url", ""), "kind": kind,
                     "detail": f"matched the profile '{p.get('name')}'", "date": C.today().isoformat(),
                     "source_url": res.get("url", ""), "tags": ["exa", p.get("name", "")]}, dry=dry)
            stats["queued"] += 1
    return stats


def main():
    C.load_dotenv()
    p = argparse.ArgumentParser()
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--config", default=os.path.join(C.HOME, "config.json"))
    a = p.parse_args()
    if C.killed("exa_source"):
        print("[exa] off file present: stopped")
        return
    cfg = C.read_json(a.config, {}) or C.read_json(os.path.join(C.HERE, "config.example.json"), {})
    print("[exa]", run(cfg, a.dry_run))
    if not a.dry_run:
        C.heartbeat("exa_source")


if __name__ == "__main__":
    main()
