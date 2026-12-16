#!/usr/bin/env python3
"""Hiring signals from public applicant tracking system (ATS) job boards. No keys.

  python3 -m sources.ats_boards --boards data/ats_boards.csv --dry-run
  python3 -m sources.ats_boards --discover "account executive" --pages 3 --dry-run

data/ats_boards.csv columns: company,domain,ats,slug   (ats: greenhouse | lever | ashby | workable | smartrecruiters)

What counts as a signal:
- a company with open GTM seats (AE, SDR, BDR, head of sales, growth, partnerships);
- 3 or more open SDR or BDR seats ranks first (a team that is scaling outbound);
- the oldest open posting age (a seat open 60+ days is a seat that is hard to fill).

Endpoints (public, checked live Oct 2026):
  Greenhouse      https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true
  Lever           https://api.lever.co/v0/postings/{slug}?mode=json   (EU boards: api.eu.lever.co)
  Ashby           https://api.ashbyhq.com/posting-api/job-board/{slug}
  Workable        https://apply.workable.com/api/v1/widget/accounts/{slug}?details=true
  SmartRecruiters https://api.smartrecruiters.com/v1/companies/{slug}/postings?limit=100
  Workable search https://jobs.workable.com/api/v1/jobs?query=...   (undocumented; cross-company discovery)

One operator's yield, Oct 2026: 36% of GTM-hiring companies and 17% of SDR-hiring companies gave at least one
verified lead. Run the agency filter on every row: sales outsourcing firms post SDR jobs too.
"""
import argparse
import csv
import datetime as dt
import re
import time
import urllib.parse

import common as C
from sources import enqueue

GTM = re.compile(r"account executive|\bae\b|sales development|business development|\b[sb]drs?\b|head of sales|"
                 r"sales director|vp,? sales|growth|partnerships|revenue|go[- ]to[- ]market|\bgtm\b", re.I)
SDR = re.compile(r"sales development|business development rep|\b[sb]drs?\b|account development rep", re.I)
NOT_SEAT = re.compile(r"manager|head of|director|vice president|\bvp\b|lead\b|enablement|recruit|intern|\bchief\b", re.I)


def _q(s):
    return urllib.parse.quote(s, safe="")


def fetch_jobs(ats, slug):
    """Returns [{"title", "posted"}] for one board. posted may be "" when the ATS does not expose it."""
    if ats == "greenhouse":
        d = C.get_json(f"https://boards-api.greenhouse.io/v1/boards/{_q(slug)}/jobs?content=true", timeout=30)
        return [{"title": j.get("title", ""), "posted": (j.get("updated_at") or "")[:10]} for j in d.get("jobs", [])]
    if ats == "lever":
        d = C.get_json(f"https://api.lever.co/v0/postings/{_q(slug)}?mode=json", timeout=30)
        return [{"title": j.get("text", ""),
                 "posted": dt.datetime.fromtimestamp(j["createdAt"] / 1000, dt.timezone.utc).date().isoformat() if j.get("createdAt") else ""}
                for j in d or []]
    if ats == "ashby":
        d = C.get_json(f"https://api.ashbyhq.com/posting-api/job-board/{_q(slug)}", timeout=60)
        return [{"title": j.get("title", ""), "posted": (j.get("publishedAt") or "")[:10]} for j in d.get("jobs", [])]
    if ats == "workable":
        d = C.get_json(f"https://apply.workable.com/api/v1/widget/accounts/{_q(slug)}?details=true", timeout=30)
        return [{"title": j.get("title", ""), "posted": (j.get("published_on") or j.get("created_at") or "")[:10]}
                for j in d.get("jobs", [])]
    if ats == "smartrecruiters":
        d = C.get_json(f"https://api.smartrecruiters.com/v1/companies/{_q(slug)}/postings?limit=100", timeout=30)
        return [{"title": j.get("name", ""), "posted": (j.get("releasedDate") or "")[:10]} for j in d.get("content", [])]
    raise ValueError(f"unknown ats {ats}")


def signal_for(company, domain, jobs):
    gtm = [j for j in jobs if GTM.search(j["title"])]
    if not gtm:
        return None
    sdr_seats = [j for j in gtm if SDR.search(j["title"]) and not NOT_SEAT.search(j["title"])]
    dates = sorted(j["posted"] for j in gtm if j["posted"])
    oldest = dates[0] if dates else ""
    titles = sorted({j["title"] for j in gtm})[:3]
    detail = f"{len(gtm)} open go-to-market roles ({'; '.join(titles)})"
    tags = ["hiring_gtm"] + (["sdr_seats_3plus"] if len(sdr_seats) >= 3 else [])
    return {"company": company, "domain": domain, "kind": "hiring", "detail": detail,
            "date": dates[-1] if dates else C.today().isoformat(), "source_url": "", "tags": tags,
            "sdr_seats": len(sdr_seats), "oldest_posting": oldest}


def scan(boards_csv, dry):
    n = 0
    with open(boards_csv, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            try:
                jobs = fetch_jobs(r["ats"].strip().lower(), r["slug"].strip())
            except (C.HttpError, ValueError) as e:
                print(f"   [ats] {r.get('company')}: {e}")
                continue
            s = signal_for(r["company"], r.get("domain", ""), jobs)
            if s:
                enqueue(s, dry=dry)
                n += 1
            time.sleep(1)                              # be polite: one board a second (Lever asks for this)
    return n


def discover(query, pages, dry):
    """Workable's cross-company search returns company name, website and posting date. Undocumented: treat it as a
    bonus source and stop on the first error."""
    n, token = 0, None
    for _ in range(pages):
        q = {"query": query}
        if token:
            q["pageToken"] = token
        try:
            d = C.get_json("https://jobs.workable.com/api/v1/jobs?" + urllib.parse.urlencode(q), timeout=30)
        except C.HttpError as e:
            print(f"   [workable search] {e}")
            break
        for j in d.get("jobs", []):
            co = j.get("company") or {}
            if not GTM.search(j.get("title", "")):
                continue
            enqueue({"company": co.get("title", ""), "domain": co.get("website", ""), "kind": "hiring",
                     "detail": f"hiring: {j.get('title', '')}", "date": (j.get("created") or "")[:10] or C.today().isoformat(),
                     "source_url": j.get("url", ""), "tags": ["hiring_gtm", "workable_search"]}, dry=dry)
            n += 1
        token = d.get("nextPageToken")
        if not token:
            break
        time.sleep(2)
    return n


def main():
    C.load_dotenv()
    p = argparse.ArgumentParser()
    p.add_argument("--boards", help="CSV with company,domain,ats,slug")
    p.add_argument("--discover", help="Workable search query, for example 'account executive'")
    p.add_argument("--pages", type=int, default=3)
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()
    if C.killed("ats_boards"):
        print("[ats] off file present: stopped")
        return
    out = {}
    if a.boards:
        out["boards"] = scan(a.boards, a.dry_run)
    if a.discover:
        out["discovered"] = discover(a.discover, a.pages, a.dry_run)
    print("[ats]", out)
    if not a.dry_run:
        C.heartbeat("ats_boards")


if __name__ == "__main__":
    main()
