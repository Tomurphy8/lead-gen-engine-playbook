"""The email waterfall. Run the steps in order and stop at the first verified address.

1. A published address for this person on the company's own site, or the domain's proven pattern
   (learned from any verified address you already hold at that domain).
2. Pattern guesses checked with MillionVerifier, in PATTERNS order, proven pattern first.
   - "ok" ends the search and records the pattern for the domain.
   - "catch_all" on the proven pattern is kept (catch-all lane). "catch_all" on any other guess ends the guesses
     at that domain, because every guess would pass. The domain is marked catch-all.
   - "invalid" and "unknown" move to the next guess.
3. Paid finders in the configured order, only for named buyers at fit companies that steps 1 and 2 missed.
   A finder that needs a full last name is skipped when only a masked last name is known.
   Every found address is verified again. Only "ok" is kept, or "catch_all" under the keep rule.

Each result carries `email_source`, so a list can report which step found each address and what it cost.
"""
import re
import unicodedata

import common as C
import finders as F
from verify import keep

PATTERNS = ["first", "first.last", "firstlast", "flast", "first.l"]


def ascii_name(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]", "", s)


def parts(first, last="", last_hint=""):
    """(first, last, last initial) in ASCII. The initial can come from a masked last name such as "Gi***t"."""
    f = ascii_name(first.split()[0] if first else "")
    l = ascii_name(last.split()[-1]) if last else ""
    li = (l or ascii_name(last_hint))[:1]
    return f, l, li


def pattern_email(pattern, f, l, li, domain):
    local = {
        "first": f,
        "first.last": l and f"{f}.{l}",
        "firstlast": l and f + l,
        "flast": l and f[:1] + l,
        "first.l": li and f"{f}.{li}",
    }[pattern]
    return f"{local}@{domain}" if local and len(local) >= 2 else ""


def learn_pattern(email, first, last):
    """Which PATTERNS entry produced a known address, or None. Use it on any verified address you hold."""
    local, _, domain = email.lower().partition("@")
    f, l, li = parts(first, last)
    for p in PATTERNS:
        if pattern_email(p, f, l, li, domain) == f"{local}@{domain}":
            return p
    return None


def full_last_matches(mask, full_last):
    """Accept a full last name from another source only when it fits a masked one: "Gi***t" needs a name that
    starts with "gi" and ends with "t". Never invent the rest of a masked name."""
    name = ascii_name(full_last)
    if not name:
        return False
    if not mask:
        return False      # fail closed: without a mask there is nothing to check the name against
    if "*" not in mask:
        return name == ascii_name(mask)
    head = re.match(r"[^*]+", mask)
    tail = re.search(r"[^*]+$", mask)
    if head and not name.startswith(ascii_name(head.group())):
        return False
    if tail and not name.endswith(ascii_name(tail.group())):
        return False
    return True


class Waterfall:
    """state: patterns.json {domain: pattern} and catch_all_domains.json {domain: date}."""

    def __init__(self, cfg, verifier, budget, dry=False):
        w = cfg.get("waterfall", {})
        self.patterns = w.get("patterns", PATTERNS)
        self.paid_order = [x for x in w.get("paid_order", []) if x in F.FINDERS and x not in w.get("off", [])]
        self.paid_ok = w.get("paid_enabled", False)
        self.verifier = verifier
        self.budget = budget
        self.dry = dry
        self.pat_path = C.STATE + "/patterns.json"
        self.ca_path = C.STATE + "/catch_all_domains.json"
        self.proven = C.read_json(self.pat_path, {})
        self.catch_all = C.read_json(self.ca_path, {})
        self.stats = {}

    def _count(self, k):
        self.stats[k] = self.stats.get(k, 0) + 1

    def save(self):
        if not self.dry:
            C.write_json(self.pat_path, self.proven)
            C.write_json(self.ca_path, self.catch_all)

    def find(self, person, domain):
        """person: {"first_name", "last_name"?, "last_name_masked"?, "published_email"?}.
        Returns {"email", "email_source", "verify_result", "lane"} or None."""
        first = person.get("first_name") or ""
        last = person.get("last_name") or ""
        mask = person.get("last_name_masked") or ""
        f, l, li = parts(first, last, mask)
        if not f:
            self._count("no first name")
            return None

        # Step 1: published address on the company site
        pub = (person.get("published_email") or "").lower()
        if pub.endswith("@" + domain):
            res = self.verifier.check(pub)
            k, lane = keep(res, on_proven_pattern=False)
            if k or res == "dry":
                self._count("step1 published")
                return {"email": pub, "email_source": "published", "verify_result": res, "lane": lane or "main"}

        # Step 2: pattern guesses, proven pattern first
        hit = self._guesses(f, l, li, domain)
        if hit:
            return hit

        # Step 3: paid finders, only when enabled and only on rows the free steps missed
        if not self.paid_ok:
            self._count("paid steps off")
            return None
        for name in self.paid_order:
            fn, needs_full = F.FINDERS[name]
            if needs_full and not l:
                self._count(f"{name} skipped: no full last name")
                continue
            em, note = fn(first, last, domain, self.budget, dry=self.dry)
            self._count(f"{name} {note}")
            if note == "cap reached":
                continue
            if not em:
                continue
            res = self.verifier.check(em)
            k, lane = keep(res, finder_verified=note.startswith("found"))
            if k:
                self._count(f"{name} kept {res}")
                return {"email": em, "email_source": name, "verify_result": res, "lane": lane}
        return None

    def _guesses(self, f, l, li, domain):
        proven = self.proven.get(domain)
        order = ([proven] if proven in self.patterns else []) + [p for p in self.patterns if p != proven]
        if domain in self.catch_all:
            order = [proven] if proven else []       # only the proven pattern can be kept on a catch-all domain
        for p in order:
            em = pattern_email(p, f, l, li, domain)
            if not em:
                continue
            res = self.verifier.check(em)
            self._count(f"guess {res}")
            if res == "budget":
                return None
            if res == "dry":
                continue                             # a dry run prints the plan and keeps going
            if res == "ok":
                self.proven[domain] = p
                return {"email": em, "email_source": "proven_pattern" if p == proven else "pattern_guess",
                        "verify_result": "ok", "lane": "main"}
            if res == "catch_all":
                if p == proven:
                    return {"email": em, "email_source": "proven_pattern", "verify_result": "catch_all",
                            "lane": "catch_all"}
                self.catch_all[domain] = C.today().isoformat()
                self._count("domain marked catch-all")
                return None
        return None
