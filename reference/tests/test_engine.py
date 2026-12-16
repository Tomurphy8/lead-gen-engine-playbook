"""Offline tests for the reference engine. No network, no keys, no spend.

  cd reference && python3 -m unittest discover -s tests -v
"""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = tempfile.mkdtemp(prefix="lead-engine-test-")
os.environ["LEAD_ENGINE_HOME"] = TMP          # state and data go to a temp folder
sys.path.insert(0, os.path.dirname(HERE))

import common as C            # noqa: E402
import finders as F           # noqa: E402
import people as P            # noqa: E402
import waterfall as W         # noqa: E402
from exclusions import Exclusions  # noqa: E402
from sources import funding_feeds as FF  # noqa: E402
from verify import keep       # noqa: E402

CFG = {"budgets": {"monthly_usd_total": 1.0, "daily_calls": {"millionverifier": 5}, "daily_usd": {"exa": 0.05}},
       "waterfall": {"paid_enabled": True, "paid_order": ["icypeas", "findymail"]}}


class FakeVerifier:
    """Answers from a dict; counts checks."""

    def __init__(self, answers, default="invalid"):
        self.answers, self.default, self.calls = answers, default, []

    def check(self, email):
        self.calls.append(email)
        return self.answers.get(email, self.default)


class TestPatterns(unittest.TestCase):
    def test_pattern_order_and_shapes(self):
        f, l, li = W.parts("Jane", "Doe-Smith")
        got = [W.pattern_email(p, f, l, li, "example.com") for p in W.PATTERNS]
        self.assertEqual(got, ["jane@example.com", "jane.doesmith@example.com", "janedoesmith@example.com",
                               "jdoesmith@example.com", "jane.d@example.com"])

    def test_masked_last_name_gives_initial_only(self):
        f, l, li = W.parts("Jane", "", "Gi***t")
        self.assertEqual((f, l, li), ("jane", "", "g"))
        self.assertEqual(W.pattern_email("first.last", f, l, li, "example.com"), "")
        self.assertEqual(W.pattern_email("first.l", f, l, li, "example.com"), "jane.g@example.com")

    def test_learn_pattern(self):
        self.assertEqual(W.learn_pattern("j.doe@example.com", "Jane", "Doe"), None)
        self.assertEqual(W.learn_pattern("jdoe@example.com", "Jane", "Doe"), "flast")

    def test_mask_match(self):
        self.assertTrue(W.full_last_matches("Gi***t", "Gilbert"))
        self.assertFalse(W.full_last_matches("Gi***t", "Gibson"))
        self.assertFalse(W.full_last_matches("Gi***t", ""))


class TestKeepRule(unittest.TestCase):
    def test_keep(self):
        self.assertEqual(keep("ok"), (True, "main"))
        self.assertEqual(keep("catch_all"), (False, ""))
        self.assertEqual(keep("catch_all", on_proven_pattern=True), (True, "catch_all"))
        self.assertEqual(keep("catch_all", finder_verified=True, catch_all_check="undeliverable"), (False, ""))
        self.assertEqual(keep("invalid", on_proven_pattern=True), (False, ""))
        self.assertEqual(keep("unknown"), (False, ""))


class TestWaterfall(unittest.TestCase):
    def setUp(self):
        for f in os.listdir(TMP):
            p = os.path.join(TMP, f)
            if os.path.isdir(p):
                for g in os.listdir(p):
                    os.remove(os.path.join(p, g))
        self.budget = C.Budget(CFG)

    def wf(self, answers, paid=False):
        cfg = dict(CFG, waterfall=dict(CFG["waterfall"], paid_enabled=paid))
        v = FakeVerifier(answers)
        return W.Waterfall(cfg, v, self.budget, dry=False), v

    def test_stops_at_first_ok_and_learns_pattern(self):
        wf, v = self.wf({"jane.doe@example.com": "ok"})
        hit = wf.find({"first_name": "Jane", "last_name": "Doe"}, "example.com")
        self.assertEqual(hit["email"], "jane.doe@example.com")
        self.assertEqual(v.calls, ["jane@example.com", "jane.doe@example.com"])
        self.assertEqual(wf.proven["example.com"], "first.last")
        # next person at the same domain: proven pattern is tried first
        wf.verifier = FakeVerifier({"sam.lee@example.com": "ok"})
        hit = wf.find({"first_name": "Sam", "last_name": "Lee"}, "example.com")
        self.assertEqual(wf.verifier.calls, ["sam.lee@example.com"])
        self.assertEqual(hit["email_source"], "proven_pattern")

    def test_catch_all_on_a_guess_ends_guessing(self):
        wf, v = self.wf({"jane@example.com": "catch_all"}, paid=False)
        hit = wf.find({"first_name": "Jane", "last_name": "Doe"}, "example.com")
        self.assertIsNone(hit)
        self.assertEqual(v.calls, ["jane@example.com"])
        self.assertIn("example.com", wf.catch_all)

    def test_catch_all_on_proven_pattern_is_kept_in_its_own_lane(self):
        wf, v = self.wf({"jane.doe@example.com": "catch_all"})
        wf.proven["example.com"] = "first.last"
        hit = wf.find({"first_name": "Jane", "last_name": "Doe"}, "example.com")
        self.assertEqual((hit["email"], hit["lane"]), ("jane.doe@example.com", "catch_all"))

    def test_paid_full_name_finder_skipped_without_last_name(self):
        calls = []
        saved = dict(F.FINDERS)
        try:
            F.FINDERS["findymail"] = (lambda *a, **k: calls.append(a) or ("", "not found"), True)
            F.FINDERS["icypeas"] = (lambda first, last, d, b, dry=False: ("", "not found"), False)
            wf, v = self.wf({}, paid=True)
            hit = wf.find({"first_name": "Jane", "last_name_masked": "Gi***t"}, "example.com")
            self.assertIsNone(hit)
            self.assertEqual(v.calls, ["jane@example.com", "jane.g@example.com"])   # only patterns a first name allows
            self.assertEqual(calls, [])                                     # findymail needs a full last name
            self.assertIn("findymail skipped: no full last name", wf.stats)
            self.assertIn("icypeas not found", wf.stats)
        finally:
            F.FINDERS.clear()
            F.FINDERS.update(saved)

    def test_paid_finder_answer_is_verified_before_keep(self):
        saved = dict(F.FINDERS)
        try:
            F.FINDERS["icypeas"] = (lambda first, last, d, b, dry=False: ("jane.gilbert@example.com", "found"), False)
            wf, v = self.wf({"jane.gilbert@example.com": "ok"}, paid=True)
            hit = wf.find({"first_name": "Jane", "last_name_masked": "Gi***t"}, "example.com")
            self.assertEqual((hit["email"], hit["email_source"]), ("jane.gilbert@example.com", "icypeas"))
            self.assertEqual(v.calls[-1], "jane.gilbert@example.com")
            wf2, v2 = self.wf({"jane.gilbert@example.com": "invalid"}, paid=True)
            F.FINDERS["findymail"] = (lambda *a, **k: ("", "not found"), True)
            self.assertIsNone(wf2.find({"first_name": "Jane", "last_name_masked": "Gi***t"}, "example.com"))
        finally:
            F.FINDERS.clear()
            F.FINDERS.update(saved)

    def test_paid_off_by_default(self):
        wf, v = self.wf({}, paid=False)
        self.assertIsNone(wf.find({"first_name": "Jane", "last_name": "Doe"}, "example.com"))
        self.assertIn("paid steps off", wf.stats)


class TestBudget(unittest.TestCase):
    def test_daily_call_cap_and_monthly_cap(self):
        b = C.Budget(CFG, path=os.path.join(TMP, "b.json"))
        for _ in range(5):
            self.assertTrue(b.ok("millionverifier"))
            b.spend("millionverifier", usd=0.0039)
        self.assertFalse(b.ok("millionverifier"))
        self.assertFalse(b.ok("exa", usd=0.06))      # over the daily dollar cap
        self.assertFalse(b.ok("other", usd=1.5))     # over the monthly cap


class TestExclusions(unittest.TestCase):
    def test_layers(self):
        os.makedirs(os.path.join(TMP, "data"), exist_ok=True)
        with open(os.path.join(TMP, "data", "dnc.txt"), "w") as f:
            f.write("blocked.com\n")
        ex = Exclusions({"exclusions": {"domains_file": "data/dnc.txt"}})
        self.assertEqual(ex.domain("https://www.blocked.com/about"), "do-not-contact domain")
        self.assertEqual(ex.domain("gmail.com"), "free mailbox domain")
        self.assertEqual(ex.email("support@example.org"), "role mailbox")
        self.assertIsNone(ex.domain("example.org"))
        self.assertEqual(ex.company("Northwind Growth Agency"), "agency or services firm")
        self.assertEqual(ex.person("A Person", "Board Advisor"), "title out of scope")
        ex.mark_contacted("example.org")
        self.assertTrue(ex.domain("example.org").startswith("cooldown"))


class TestPeople(unittest.TestCase):
    def test_size_bands(self):
        bands = [{"max_staff": 50, "founders": 2}, {"max_staff": 250, "founders": 1, "sales_leaders": 1},
                 {"max_staff": 500, "sales_leaders": 2, "fallback_founders": 1}]
        ppl = [{"first_name": "A", "title": "Co-Founder & CEO"}, {"first_name": "B", "title": "Founder"},
               {"first_name": "C", "title": "VP Sales"}]
        self.assertEqual([p["first_name"] for p in P.pick_people(ppl, 20, bands)], ["A", "B"])
        self.assertEqual([p["first_name"] for p in P.pick_people(ppl, 120, bands)], ["A", "C"])
        self.assertEqual([p["first_name"] for p in P.pick_people(ppl, 400, bands)], ["C"])
        self.assertEqual(P.pick_people(ppl, 900, bands), [])

    def test_merge_respects_mask(self):
        apollo = [{"first_name": "Jane", "last_name": "", "last_name_masked": "Gi***t", "title": "CEO"}]
        site = [{"first_name": "Jane", "last_name": "Gibson", "title": "CEO"},
                {"first_name": "Jane", "last_name": "Gilbert", "title": "CEO"}]
        merged = P.merge_names(apollo, site)
        self.assertEqual(merged[0]["last_name"], "Gilbert")


class TestFunding(unittest.TestCase):
    def test_headlines(self):
        self.assertEqual(FF.funding_signal("Acme Pay raises $12M Series A to expand to Europe")["company"], "Acme Pay")
        self.assertIsNone(FF.funding_signal("The biggest rounds this week: Acme raises $20M"))
        self.assertIsNone(FF.funding_signal("Northwind raises $90M Series C"))
        self.assertIsNone(FF.funding_signal("Big Fund closes $200M fund III"))

    def test_feed_with_entity_is_refused(self):
        bad = '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]><rss><channel><item><title>&a;</title></item></channel></rss>'
        try:
            import defusedxml  # noqa: F401
            has_defused = True
        except ImportError:
            has_defused = False
        if not has_defused:
            self.assertEqual(FF.parse_feed(bad), [])


class TestRedaction(unittest.TestCase):
    def test_secret_values_removed(self):
        os.environ["DEMO_API_KEY"] = "abcd1234efgh5678"
        self.assertNotIn("abcd1234efgh5678", C.redact("failed GET https://x.test/?k=abcd1234efgh5678"))
        del os.environ["DEMO_API_KEY"]

    def test_placeholders_count_as_missing(self):
        os.environ["DEMO_TOKEN"] = "your_key_here"
        self.assertIsNone(C.env("DEMO_TOKEN"))
        del os.environ["DEMO_TOKEN"]


if __name__ == "__main__":
    unittest.main()
