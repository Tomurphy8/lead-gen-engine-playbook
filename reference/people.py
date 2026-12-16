"""People sources: who to email at a fit company.

Order (cheapest first):
1. Apollo free people search (`/mixed_people/api_search`): first name, title, masked last name ("Gi***t"),
   has_email. It answered with 0 credits in Oct 2026. It never returns a full last name.
2. The company's own team, about and leadership pages: full names with titles. A light model can extract them
   for about $0.001 a company (one operator's estimate, Oct 2026). `team_page_people` below is a plain-regex
   starting point; TODO: swap in your own extractor.
3. Officer registers: UK Companies House officers (free key), SEC Form D related persons (free, no key).
4. A paid people search (AI Ark, Icypeas find-people, Prospeo search-person) only for fit companies with no
   named buyer after steps 1 to 3.

Then `pick_people` applies the size-band rule.
"""
import re
import urllib.parse

import common as C
from waterfall import full_last_matches

CEO = re.compile(r"\b(ceo|chief executive|co-?founder|founder|managing director|owner)\b", re.I)
SALES_LEADER = re.compile(r"\b(chief revenue|cro|vp,? (of )?sales|vice president,? (of )?sales|head of sales|"
                          r"sales director|director of sales|head of growth|head of business development|"
                          r"vp,? (of )?business development|chief commercial|cco)\b", re.I)
SENIORITIES = ["owner", "founder", "c_suite", "partner", "vp", "head", "director"]


def apollo_free_people(domain):
    """Free Apollo people search for one domain. Returns a list of dicts or [] (no key, error, or no people)."""
    key = C.env("APOLLO_API_KEY")
    if not key:
        return []
    body = {"q_organization_domains_list": [domain], "person_seniorities": SENIORITIES, "page": 1, "per_page": 50}
    try:
        r = C.post_json("https://api.apollo.io/api/v1/mixed_people/api_search", body,
                        headers={"x-api-key": key}, timeout=40)
    except C.HttpError as e:
        print(f"   [apollo people] {e}")
        return []
    out = []
    for p in r.get("people") or []:
        out.append({"first_name": p.get("first_name") or "",
                    "last_name": p.get("last_name") if "*" not in (p.get("last_name") or "*") else "",
                    "last_name_masked": p.get("last_name_obfuscated") or "",
                    "title": p.get("title") or "",
                    "has_email": p.get("has_email"),
                    "source": "apollo_free"})
    return out


NAME_TITLE = re.compile(r"([A-Z][a-z]+(?:[-' ][A-Z][a-z]+){1,2})\s*[,|\-:\n]\s*((?:Co-?)?Founder|CEO|Chief [A-Z][a-z]+ "
                        r"Officer|Head of [A-Z][a-z]+|VP [A-Za-z ]{3,30}|Managing Director)")


def team_page_people(domain, paths=("/team", "/about", "/about-us", "/company", "/leadership")):
    """Very small starting point: read a few pages and match "Name, Title" pairs. TODO: replace with a model-based
    extractor (send page text, ask for JSON {name, title}); keep only people whose first name matches the Apollo
    first name when both exist."""
    found = []
    for path in paths:
        try:
            html = C.get_text(f"https://{domain}{path}", timeout=10)
        except C.HttpError:
            continue
        text = re.sub(r"<[^>]+>", "\n", html)
        for name, title in NAME_TITLE.findall(text):
            first, *rest = name.split()
            found.append({"first_name": first, "last_name": " ".join(rest), "title": title, "source": f"site{path}"})
        if found:
            break
    return found


def companies_house_officers(company_number):
    """UK officers with role and resigned date (free key; HTTP Basic with the key as user name). Keep active
    directors only; email executive officers, not nominee directors."""
    key = C.env("COMPANIES_HOUSE_API_KEY")
    if not key:
        return []
    import base64
    auth = base64.b64encode(f"{key}:".encode()).decode()
    url = (f"https://api.company-information.service.gov.uk/company/{urllib.parse.quote(company_number)}"
           f"/officers?items_per_page=100")
    try:
        r = C.get_json(url, headers={"Authorization": "Basic " + auth}, timeout=30)
    except C.HttpError:
        return []
    out = []
    for o in r.get("items") or []:
        if o.get("resigned_on") or o.get("officer_role") not in ("director", "llp-designated-member", "llp-member"):
            continue
        last, _, first = (o.get("name") or "").partition(",")
        out.append({"first_name": first.strip().split(" ")[0].title(), "last_name": last.strip().title(),
                    "title": (o.get("occupation") or "Director").title(), "source": "companies_house"})
    return out


def merge_names(apollo, others):
    """Fill full last names on Apollo rows from other sources, only when the name fits Apollo's mask."""
    merged = []
    for a in apollo:
        if not a.get("last_name"):
            for o in others:
                if (o.get("first_name") or "").lower() == a["first_name"].lower() and \
                        full_last_matches(a.get("last_name_masked"), o.get("last_name") or ""):
                    a = dict(a, last_name=o["last_name"], name_source=o.get("source"))
                    break
        merged.append(a)
    known = {(m["first_name"].lower(), (m.get("last_name") or "").lower()) for m in merged}
    for o in others:
        if (o["first_name"].lower(), (o.get("last_name") or "").lower()) not in known:
            merged.append(o)
    return merged


def pick_people(people, n_staff, bands):
    """The size-band rule. bands (config["people"]["bands"]), for example:
      [{"max_staff": 50, "founders": 2, "sales_leaders": 0},
       {"max_staff": 250, "founders": 1, "sales_leaders": 1},
       {"max_staff": 500, "founders": 0, "sales_leaders": 2, "fallback_founders": 1}]
    Above the last band: nobody (out of the size range)."""
    ceo = [p for p in people if CEO.search(p.get("title") or "")]
    sales = [p for p in people if SALES_LEADER.search(p.get("title") or "") and p not in ceo]
    for b in bands:
        if n_staff <= b["max_staff"]:
            picked = ceo[:b.get("founders", 0)] + sales[:b.get("sales_leaders", 0)]
            if not picked:
                picked = ceo[:b.get("fallback_founders", 0)] or sales[:1]
            return picked
    return []
