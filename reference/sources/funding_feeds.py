#!/usr/bin/env python3
"""Funding signals from free RSS feeds: companies that announced a pre-seed to Series B round in the last 14 days.

  python3 -m sources.funding_feeds --days 14 --dry-run

Feeds (free; checked Oct 2026). Some answer 403 to data-centre IP ranges; test each from your server.
Add a feed per region you sell into. Google News RSS search works as a catch-all.

What the parser does:
- keeps headlines with a raise verb and a round word (pre-seed, seed, Series A, Series B) or an amount;
- drops roundups ("biggest rounds this week"), fund closes ("closes $200M fund"), and Series C and later;
- takes the company name from the text before the verb ("Acme raises $12M Series A");
- leaves the domain empty. TODO: resolve the domain (search the name plus "official site", then check that the
  homepage names the company). A wrong domain sends a real email to the wrong company, so check it.

One operator's first run (25 Oct 2026): 512 items, 226 funding headlines, 29 companies queued after fit filters.
"""
import argparse
import datetime as dt
import email.utils
import re
import urllib.parse
import xml.etree.ElementTree as ET

import common as C
from sources import enqueue

GOOGLE_NEWS = "https://news.google.com/rss/search?hl=en-US&gl=US&ceid=US:en&q="
FEEDS = [
    ("crunchbase-news", "https://news.crunchbase.com/sections/venture/feed/"),
    ("techcrunch-fundraising", "https://techcrunch.com/category/fundraising/feed/"),
    ("eu-startups", "https://www.eu-startups.com/category/fundin/feed/"),
    ("tech-eu", "https://tech.eu/feed/"),
    ("uktn", "https://www.uktech.news/feed"),
    ("betakit", "https://betakit.com/feed/"),
    ("google-news-payments", GOOGLE_NEWS + urllib.parse.quote('payments startup raises "series a" OR seed')),
]

RAISE = re.compile(r"\b(raises|raised|secures|secured|lands|closes|bags|nabs|announces)\b", re.I)
ROUND = re.compile(r"\b(pre-?seed|seed|series [ab])\b", re.I)
LATE = re.compile(r"\bseries [c-z]\b|\bipo\b", re.I)
AMOUNT = re.compile(r"[$€£]\s?\d+(?:\.\d+)?\s?(?:m|mn|million|k|bn|billion)\b", re.I)
SKIP = re.compile(r"\b(this week|roundup|round-up|biggest rounds|weekly|funding news|closes .{0,20}fund|"
                  r"new fund|fund (i|ii|iii|iv|v)\b)", re.I)


MAX_FEED_BYTES = 5_000_000


def parse_feed(xml_text):
    """Parse an RSS feed from an untrusted host. Uses defusedxml when it is installed. Without it, a feed that
    declares a DOCTYPE or ENTITY (the entry point for entity-expansion attacks) or passes 5 MB is refused."""
    items = []
    if len(xml_text) > MAX_FEED_BYTES:
        return items
    try:
        from defusedxml.ElementTree import fromstring as safe_fromstring
    except ImportError:
        if re.search(r"<!\s*(DOCTYPE|ENTITY)", xml_text, re.I):
            return items
        safe_fromstring = ET.fromstring
    try:
        root = safe_fromstring(xml_text)
    except Exception:
        return items
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        pub = it.findtext("pubDate") or ""
        try:
            d = email.utils.parsedate_to_datetime(pub).date()
        except (TypeError, ValueError):
            d = None
        items.append({"title": title, "link": link, "date": d})
    return items


def funding_signal(title):
    """Returns {"company", "round", "amount"} for a single-company funding headline, else None."""
    if SKIP.search(title) or LATE.search(title) or not RAISE.search(title):
        return None
    rnd = ROUND.search(title)
    amt = AMOUNT.search(title)
    if not rnd and not amt:
        return None
    company = RAISE.split(title, maxsplit=1)[0].strip(" :-,")
    company = re.sub(r"^(exclusive|breaking|funding)\s*[:|]\s*", "", company, flags=re.I)
    company = re.split(r",\s| - | \| ", company)[0].strip()
    if not company or len(company.split()) > 6:
        return None
    return {"company": company, "round": rnd.group(0).title() if rnd else "", "amount": amt.group(0) if amt else ""}


def run(days, dry):
    since = C.today() - dt.timedelta(days=days)
    stats = {"items": 0, "funding": 0, "queued": 0, "errors": 0}
    seen = set()
    for name, url in FEEDS:
        try:
            items = parse_feed(C.get_text(url, timeout=30))
        except C.HttpError as e:
            stats["errors"] += 1
            print(f"   [funding] {name}: {e}")
            continue
        for it in items:
            stats["items"] += 1
            if it["date"] and it["date"] < since:
                continue
            s = funding_signal(it["title"])
            if not s:
                continue
            stats["funding"] += 1
            key = s["company"].lower()
            if key in seen:
                continue
            seen.add(key)
            what = " ".join(x for x in (s["amount"], s["round"]) if x) or "a round"
            d = it["date"] or C.today()
            enqueue({"company": s["company"], "domain": "", "kind": "fundraise",
                     "detail": f"announced {what} on {d:%d %b %Y}", "date": d.isoformat(),
                     "source_url": it["link"], "funding": [[d.isoformat(), s["round"] or s["amount"]]],
                     "tags": [name]}, dry=dry)
            stats["queued"] += 1
    return stats


def main():
    C.load_dotenv()
    p = argparse.ArgumentParser()
    p.add_argument("--days", type=int, default=14)
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()
    if C.killed("funding_feeds"):
        print("[funding] off file present: stopped")
        return
    print("[funding]", run(a.days, a.dry_run))
    if not a.dry_run:
        C.heartbeat("funding_feeds")


if __name__ == "__main__":
    main()
