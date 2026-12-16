"""Exclusions: one class that every path calls before any paid step and before any upload.

Layers (each is a plain text file, one entry a line, paths set in config["exclusions"]):
- do-not-contact companies, domains and people (anyone who asked to be removed, plus your own list);
- customers, open opportunities and partners (export from your CRM daily);
- investors, competitors and agencies (name and description rules below, plus a file);
- every domain already in any sequencer campaign (rebuild from the sequencer API, never from a stale copy);
- a cooldown per company: no new person at a company that was emailed in the last N days.

Each check returns a reason string when the row must be dropped, or None when it may continue.
Do not copy these lists into scripts. Load them through this class so one edit reaches every path.
"""
import datetime as dt
import os
import re

import common as C

# Generic rules. Tune them to your market. Review a sample of dropped rows each month to catch false drops.
AGENCY = re.compile(r"\bagenc(y|ies)\b|\bmarketing\b|\badvertis|\bcreative\b|\bbranding\b|\bseo\b|\bstudio\b|"
                    r"\bconsultanc(y|ies)\b|\bstaffing\b|\brecruit", re.I)
INVESTOR = re.compile(r"\b(capital|ventures|vc|fund|holdings|asset management|private equity)\b", re.I)
BAD_TITLE = re.compile(r"investor|board|advis|intern|assistant|recruit|talent|former|chief of staff", re.I)
ROLE_LOCAL = {"info", "hello", "support", "sales", "contact", "admin", "careers", "jobs", "hr", "billing",
              "privacy", "legal", "press", "media", "team", "office", "noreply", "no-reply"}
FREE_MAIL = {"gmail.com", "googlemail.com", "yahoo.com", "outlook.com", "hotmail.com", "live.com", "icloud.com",
             "me.com", "aol.com", "proton.me", "protonmail.com", "gmx.com", "gmx.de", "web.de", "yandex.ru",
             "mail.com", "zoho.com"}


def _lines(path):
    if not path:
        return set()
    p = path if os.path.isabs(path) else os.path.join(C.HOME, path)
    try:
        with open(p, encoding="utf-8") as f:
            return {ln.strip().lower() for ln in f if ln.strip() and not ln.startswith("#")}
    except FileNotFoundError:
        return set()


def norm_company(name):
    n = re.sub(r"[^a-z0-9 ]", " ", (name or "").lower())
    n = re.sub(r"\b(inc|ltd|llc|limited|plc|gmbh|sa|sas|bv|ag|corp|corporation|co|company|group|holdings)\b", " ", n)
    return re.sub(r"\s+", " ", n).strip()


class Exclusions:
    def __init__(self, cfg):
        x = cfg.get("exclusions", {})
        self.domains = {C.domain_of(d) for d in _lines(x.get("domains_file"))}
        self.companies = {norm_company(c) for c in _lines(x.get("companies_file"))}
        self.people = _lines(x.get("people_file"))
        self.emails = _lines(x.get("emails_file"))
        self.competitors = {norm_company(c) for c in _lines(x.get("competitors_file"))}
        self.sequencer_domains = {C.domain_of(d) for d in _lines(x.get("sequencer_domains_file"))}
        self.cooldown_days = int(cfg.get("cooldown_days", 90))
        self.contacted = C.read_json(os.path.join(C.STATE, "contacted_domains.json"), {})   # domain -> last send date

    def domain(self, d):
        d = C.domain_of(d)
        if not d:
            return "no domain"
        if d in FREE_MAIL:
            return "free mailbox domain"
        if d in self.domains:
            return "do-not-contact domain"
        if d in self.sequencer_domains:
            return "already in a sequencer campaign"
        last = self.contacted.get(d)
        if last and (C.today() - dt.date.fromisoformat(last)).days < self.cooldown_days:
            return f"cooldown ({self.cooldown_days} days)"
        return None

    def company(self, name, description="", industry=""):
        n = norm_company(name)
        if n and n in self.companies:
            return "do-not-contact company"
        if n and n in self.competitors:
            return "competitor"
        if AGENCY.search(name or "") or AGENCY.search(industry or ""):
            return "agency or services firm"
        if INVESTOR.search(name or "") and not description:
            return "looks like an investor (check the homepage)"
        return None

    def person(self, full_name, title=""):
        if (full_name or "").strip().lower() in self.people:
            return "do-not-contact person"
        if BAD_TITLE.search(title or ""):
            return "title out of scope"
        return None

    def email(self, address):
        a = (address or "").strip().lower()
        if a in self.emails:
            return "unsubscribed or do-not-contact address"
        local, _, dom = a.partition("@")
        if local in ROLE_LOCAL:
            return "role mailbox"
        return self.domain(dom)

    def mark_contacted(self, domain, dry=False):
        self.contacted[C.domain_of(domain)] = C.today().isoformat()
        if not dry:
            C.write_json(os.path.join(C.STATE, "contacted_domains.json"), self.contacted)
