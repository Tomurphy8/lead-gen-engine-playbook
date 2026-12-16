"""Company sources write candidates to one queue (state/queue.jsonl). The engine reads the queue.

Candidate schema (one JSON object a line):
  company      str   company name as the source gives it
  domain       str   bare domain when known ("" lets the engine try to resolve it)
  kind         str   licence | event | hiring | fundraise | lookalike | category | tech_change | rescue
  detail       str   the fact behind the signal, written so a person can check it
  date         str   YYYY-MM-DD of the signal (a licence date, a posting date, an announcement date)
  source_url   str   where the fact can be checked
  employees    int?  staff count when the source has it
  expires      str   YYYY-MM-DD after which the engine drops the row (default: date + signal_expiry_days)
  tags         list  free tags for reporting ("vc_portfolio", "sdr_seats_3plus", ...)

Every fact in an opening line must come from these fields. A model may judge fit; it writes no facts.
"""
import datetime as dt
import os

import common as C

QUEUE = os.path.join(C.STATE, "queue.jsonl")
PRIORITY = {"event": 0, "licence": 1, "hiring": 2, "fundraise": 3, "tech_change": 4, "lookalike": 5,
            "category": 6, "rescue": 7}


def enqueue(cand, dry=False, expiry_days=45):
    c = dict(cand)
    c["domain"] = C.domain_of(c.get("domain", ""))
    c.setdefault("date", C.today().isoformat())
    if "expires" not in c:
        c["expires"] = (dt.date.fromisoformat(c["date"]) + dt.timedelta(days=expiry_days)).isoformat()
    c["queued_at"] = C.today().isoformat()
    if dry:
        print(f"   [dry] would queue {c['kind']}: {c.get('company')} ({c['domain'] or 'no domain'}) {c.get('detail', '')[:80]}")
        return c
    C.append_jsonl(QUEUE, c)
    return c


def queued_domains():
    return {r.get("domain") for r in C.read_jsonl(QUEUE) if r.get("domain")}
