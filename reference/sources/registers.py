#!/usr/bin/env python3
"""Licence registers: newly authorised firms are a dated, public signal (a firm that just got a licence is
building its go-to-market).

  python3 -m sources.registers --days 60 --dry-run

Sources (all free, no key; URLs checked live in Oct 2026; registers move files, so check them each quarter):
- UK FCA: daily CSVs of payment institutions (PSD) and e-money institutions (EMI). No website column.
- EU ESMA: MiCA interim register of crypto-asset service providers (CASPs.csv), with website and dates dd/mm/yyyy.
- Canada FINTRAC: money services businesses (reg-eng.csv, cp1252, multiline header cells), with website.
- EU EBA: PSD2 register (EUCLID). TODO: a 20 MB zip with a 220 MB JSON file; stream it or run it weekly on a box
  with memory to spare. See `eba_latest_zip_url` for the first step.

Pitfall: register files keep closed firms. Filter on active statuses before any count. On 15 Dec 2026 one operator
counted 1,174 active rows of 3,612 FCA rows (the rest were cancelled, revoked or withdrawn).
"""
import argparse
import csv
import datetime as dt
import io

import common as C
from sources import enqueue

FCA_FILE = "https://register.fca.org.uk/s/sfsites/c/servlet/servlet.FileDownload?file={fid}"
FCA_FILES = {"payment institution": "015b0000006CXC7AAO", "e-money institution": "015b0000006CWmxAAG"}
ESMA_CASPS = "https://www.esma.europa.eu/sites/default/files/2024-12/CASPS.csv"
FINTRAC_MSB = "https://fintrac-canafe.canada.ca/msb-esm/reg-eng.csv"
EBA_META = "https://euclid.eba.europa.eu/register/api/filemetadata"


def _date(s):
    s = (s or "").strip()[:10]
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return dt.datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def fca(days, dry):
    since = C.today() - dt.timedelta(days=days)
    n = 0
    for what, fid in FCA_FILES.items():
        text = C.get_text(FCA_FILE.format(fid=fid), timeout=60, encoding="utf-8-sig")
        for r in csv.DictReader(io.StringIO(text)):
            status = next((v for k, v in r.items() if k and k.endswith("Status")), "") or ""
            eff = _date(next((v for k, v in r.items() if k and "Effective Date" in k), ""))
            if not status.lower().startswith("authorised") or not eff or eff < since:
                continue
            frn = r.get("FRN", "")
            enqueue({"company": r.get("Firm", ""), "domain": "", "kind": "licence",
                     "detail": f"authorised as a UK {what} on {eff:%d %b %Y}", "date": eff.isoformat(),
                     "source_url": f"https://register.fca.org.uk/s/firm?id={frn}", "tags": ["fca"]}, dry=dry)
            n += 1
    return n


def esma(days, dry):
    since = C.today() - dt.timedelta(days=days)
    text = C.get_text(ESMA_CASPS, timeout=60, encoding="utf-8-sig")
    n = 0
    for r in csv.DictReader(io.StringIO(text)):
        d = _date(r.get("ac_authorisationNotificationDate", ""))
        if not d or d < since:
            continue
        enqueue({"company": r.get("ae_lei_name", ""), "domain": r.get("ae_website", ""), "kind": "licence",
                 "detail": f"authorised as a crypto-asset service provider under MiCA ({r.get('ae_homeMemberState', '')}) "
                           f"on {d:%d %b %Y}", "date": d.isoformat(),
                 "source_url": "https://www.esma.europa.eu/esmas-activities/digital-finance-and-innovation/"
                               "markets-crypto-assets-regulation-mica", "tags": ["mica"]}, dry=dry)
        n += 1
    return n


def fintrac(days, dry):
    since = C.today() - dt.timedelta(days=days)
    rows = list(csv.reader(io.StringIO(C.get_text(FINTRAC_MSB, timeout=90, encoding="cp1252"))))
    if not rows:
        return 0
    head = [" ".join(h.split()) for h in rows[0]]         # header cells span lines

    def col(name):
        return next((i for i, h in enumerate(head) if name.lower() in h.lower()), None)
    i_name, i_site = col("Legal name"), col("Website")
    i_date, i_status = col("Date Initial MSB Registration Approval"), col("Status")
    n = 0
    for r in rows[1:]:
        try:
            d = _date(r[i_date]) if i_date is not None else None
            if not d or d < since or (i_status is not None and "registered" not in r[i_status].lower()):
                continue
            enqueue({"company": r[i_name], "domain": r[i_site] if i_site is not None else "", "kind": "licence",
                     "detail": f"registered as a Canadian money services business on {d:%d %b %Y}",
                     "date": d.isoformat(), "source_url": "https://fintrac-canafe.canada.ca/msb-esm/public/msb-search/",
                     "tags": ["fintrac"]}, dry=dry)
            n += 1
        except (IndexError, TypeError):
            continue
    return n


def eba_latest_zip_url():
    """Step 1 of the EBA register: the metadata names the latest zip. TODO: download and stream-parse it."""
    m = C.get_json(EBA_META, timeout=30)
    return m.get("golden_copy_path_context", "") + m.get("latest_version_relative_zip_path", "")


def main():
    C.load_dotenv()
    p = argparse.ArgumentParser()
    p.add_argument("--days", type=int, default=60)
    p.add_argument("--only", default="fca,esma,fintrac")
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()
    if C.killed("registers"):
        print("[registers] off file present: stopped")
        return
    stats = {}
    for name in a.only.split(","):
        try:
            stats[name] = {"fca": fca, "esma": esma, "fintrac": fintrac}[name](a.days, a.dry_run)
        except C.HttpError as e:
            stats[name] = f"error: {e}"
    print("[registers]", stats)
    if not a.dry_run:
        C.heartbeat("registers")


if __name__ == "__main__":
    main()
