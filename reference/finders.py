"""Paid email finder connectors, used by the waterfall after the free steps miss.

Every connector:
- returns (email, note); email is "" on a miss, a missing key, a reached cap, or any error. It never raises.
- runs only when its key is set and the budget allows the call;
- drops an answer at another domain (a former employer, a parent company);
- leaves verification to the waterfall: every found address goes through MillionVerifier before it is kept.

`needs` says which inputs a finder accepts. Most finders need a full name. Icypeas also accepts a first name with
a domain and no last name (vendor docs, read 25 Oct 2026). Endpoints and fields were read from vendor docs on
12 Dec 2026; check the docs again before the first live call, because vendors change them.

Prices (USD per found email at the smallest useful plan, read 25 Oct 2026 unless noted; vendor figures; check the
vendor page): Icypeas $0.019 to $0.039, Prospeo $0.049, BetterContact $0.049, LeadMagic and Findymail $0.099 at
2,000 lookups a month (about $0.02 at full use of a $99 plan), Apollo reveal 1 credit ($0.026 on Basic, $0.20 on
top-up credits).
"""
import time

import common as C

# Price per charged unit in USD, used by the budget guard. Update from the vendor page when you buy a plan.
PRICE = {
    "icypeas": 0.039,
    "prospeo": 0.049,
    "bettercontact": 0.049,
    "leadmagic": 0.099,
    "findymail": 0.099,
    "apollo_reveal": 0.026,
}


def _same_domain(email, domain):
    return bool(email) and email.lower().rsplit("@", 1)[-1].removeprefix("www.") == domain.lower()


def _guard(budget, vendor, dry, body_preview):
    if dry:
        print(f"   [dry] {vendor} would call with {body_preview}")
        return "dry"
    if not budget.ok(vendor, usd=PRICE[vendor]):
        return "cap reached"
    return ""


# ---------------------------------------------------------------- Icypeas (first name alone is accepted)

def icypeas(first, last, domain, budget, dry=False):
    key = C.env("ICYPEAS_API_KEY")
    if not key:
        return "", "no key"
    body = {"firstname": first, "lastname": last or "", "domainOrCompany": domain}
    stop = _guard(budget, "icypeas", dry, {"domainOrCompany": domain, "has_last": bool(last)})
    if stop:
        return "", stop
    h = {"Authorization": key}
    base = "https://app.icypeas.com/api"
    try:
        r = C.post_json(f"{base}/email-search", body, headers=h, timeout=30)
        sid = ((r or {}).get("item") or {}).get("_id")
        if not sid:
            return "", "no search id"
        for _ in range(12):                       # poll for up to about a minute
            time.sleep(5)
            items = (C.post_json(f"{base}/bulk-single-searchs/read", {"id": sid}, headers=h, timeout=30) or {}).get("items")
            it = (items or [{}])[0]
            if it.get("status") in ("NONE", "SCHEDULED", "IN_PROGRESS"):
                continue
            ems = [e for e in ((it.get("results") or {}).get("emails") or [])
                   if e.get("email") and e.get("certainty") in ("ultra_sure", "sure", "probable")]
            if ems:
                budget.spend("icypeas", usd=PRICE["icypeas"])    # charged only on found (vendor)
                em = ems[0]["email"].lower()
                return (em, "found") if _same_domain(em, domain) else ("", "other domain")
            budget.spend("icypeas", usd=0.0)
            return "", "not found"
        return "", "timeout"
    except C.HttpError as e:
        print(f"   [icypeas] {e}")
        return "", "error"


# ---------------------------------------------------------------- Prospeo (full name)

def prospeo(first, last, domain, budget, dry=False):
    key = C.env("PROSPEO_API_KEY")
    if not key:
        return "", "no key"
    body = {"only_verified_email": True,
            "data": {"first_name": first, "last_name": last, "company_website": domain}}
    stop = _guard(budget, "prospeo", dry, {"company_website": domain})
    if stop:
        return "", stop
    try:
        r = C.post_json("https://api.prospeo.io/enrich-person", body, headers={"X-KEY": key}, timeout=30)
    except C.HttpError as e:
        budget.spend("prospeo", usd=0.0)
        return "", "not found" if e.status == 400 else "error"   # 400 NO_MATCH is a free miss
    em = (((r.get("person") or {}).get("email") or {}).get("email") or "").lower()
    budget.spend("prospeo", usd=PRICE["prospeo"] if em else 0.0)
    return (em, "found") if _same_domain(em, domain) else ("", "not found" if not em else "other domain")


# ---------------------------------------------------------------- Findymail (full name)

def findymail(first, last, domain, budget, dry=False):
    key = C.env("FINDYMAIL_API_KEY")
    if not key:
        return "", "no key"
    body = {"name": f"{first} {last}".strip(), "domain": domain}
    stop = _guard(budget, "findymail", dry, {"domain": domain})
    if stop:
        return "", stop
    try:
        r = C.post_json("https://app.findymail.com/api/search/name", body,
                        headers={"Authorization": "Bearer " + key}, timeout=60)
    except C.HttpError as e:
        return "", f"error {e.status}"
    em = ((r.get("contact") or {}).get("email") or "").lower()
    budget.spend("findymail", usd=PRICE["findymail"] if em else 0.0)
    return (em, "found") if _same_domain(em, domain) else ("", "not found" if not em else "other domain")


# ---------------------------------------------------------------- LeadMagic (full name)

def leadmagic(first, last, domain, budget, dry=False):
    key = C.env("LEADMAGIC_API_KEY")
    if not key:
        return "", "no key"
    body = {"first_name": first, "last_name": last, "domain": domain}
    stop = _guard(budget, "leadmagic", dry, {"domain": domain})
    if stop:
        return "", stop
    try:
        r = C.post_json("https://api.leadmagic.io/v1/people/email-finder", body, headers={"X-API-Key": key}, timeout=30)
    except C.HttpError as e:
        return "", f"error {e.status}"
    em = (r.get("email") or "").lower()
    if (r.get("status") or "").lower() == "invalid":
        em = ""
    budget.spend("leadmagic", usd=PRICE["leadmagic"] if em else 0.0)
    return (em, "found") if _same_domain(em, domain) else ("", "not found" if not em else "other domain")


# ---------------------------------------------------------------- BetterContact (full name, async)

def bettercontact(first, last, domain, budget, dry=False):
    key = C.env("BETTERCONTACT_API_KEY")
    if not key:
        return "", "no key"
    body = {"data": [{"first_name": first, "last_name": last, "company_domain": domain}],
            "enrich_email_address": True, "enrich_phone_number": False}
    stop = _guard(budget, "bettercontact", dry, {"company_domain": domain})
    if stop:
        return "", stop
    h = {"X-API-Key": key}
    try:
        r = C.post_json("https://app.bettercontact.rocks/api/v2/async", body, headers=h, timeout=30)
        rid = r.get("id")
        if not rid:
            return "", "no request id"
        for _ in range(18):                       # every 5 s for 90 s
            time.sleep(5)
            st = C.get_json(f"https://app.bettercontact.rocks/api/v2/async/{rid}", headers=h, timeout=30) or {}
            if st.get("status") != "terminated":
                continue
            row = (st.get("data") or [{}])[0]
            em = (row.get("contact_email_address") or "").lower()
            status = row.get("contact_email_address_status") or ""
            if status in ("undeliverable", "not_found"):
                em = ""
            budget.spend("bettercontact", usd=PRICE["bettercontact"] if em else 0.0)
            return (em, "found") if _same_domain(em, domain) else ("", "not found" if not em else "other domain")
        return "", "timeout"
    except C.HttpError as e:
        return "", f"error {e.status}"


# ---------------------------------------------------------------- Apollo reveal (full name, 1 credit)

def apollo_reveal(first, last, domain, budget, dry=False):
    key = C.env("APOLLO_API_KEY")
    if not key:
        return "", "no key"
    body = {"first_name": first, "last_name": last, "domain": domain, "reveal_personal_emails": False}
    stop = _guard(budget, "apollo_reveal", dry, {"domain": domain})
    if stop:
        return "", stop
    try:
        r = C.post_json("https://api.apollo.io/api/v1/people/match", body, headers={"x-api-key": key}, timeout=40)
    except C.HttpError as e:
        if e.status == 422:
            C.alert("Apollo answered 422 (credits out). The waterfall skips Apollo until the next run.")
        return "", f"error {e.status}"
    budget.spend("apollo_reveal", usd=PRICE["apollo_reveal"])   # a match costs a credit even without an email
    p = r.get("person") or {}
    em = (p.get("email") or "").lower()
    return (em, "found:" + (p.get("email_status") or "")) if _same_domain(em, domain) else ("", "not found")


# name -> (function, needs a full last name?)
FINDERS = {
    "icypeas": (icypeas, False),
    "prospeo": (prospeo, True),
    "bettercontact": (bettercontact, True),
    "leadmagic": (leadmagic, True),
    "findymail": (findymail, True),
    "apollo_reveal": (apollo_reveal, True),
}


def key_status():
    names = {"icypeas": "ICYPEAS_API_KEY", "prospeo": "PROSPEO_API_KEY", "bettercontact": "BETTERCONTACT_API_KEY",
             "leadmagic": "LEADMAGIC_API_KEY", "findymail": "FINDYMAIL_API_KEY", "apollo_reveal": "APOLLO_API_KEY"}
    return {k: ("set" if C.env(v) else "missing") for k, v in names.items()}
