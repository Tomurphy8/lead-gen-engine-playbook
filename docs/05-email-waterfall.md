# 05 Email waterfall

You get a verified email address for each named buyer at the lowest cost per lead. The waterfall tries methods in
cost order, stops at the first verified email address and verifies every result before the engine keeps it.

In this doc:

- [The order](#the-order)
- [Step 1: published email address and proven pattern](#step-1-published-email-address-and-proven-pattern)
- [Step 2: pattern guesses](#step-2-pattern-guesses)
- [Steps 3 to 8: paid finders](#steps-3-to-8-paid-finders)
- [What to expect](#what-to-expect)
- [Pitfalls](#pitfalls)

## The order

Free and near-free steps run on every buyer. Paid finders run only on named buyers at fit companies that the cheap
steps missed. Every email address from every step goes through the verifier.

Code: `reference/waterfall.py` (steps 1 and 2, the loop over paid steps) and `reference/finders.py` (one function
per paid finder). Flowchart: doc 01, diagram (b).

Prices are cost per found email address, read 25 October 2026 unless noted. Vendor plans charge only for found
email addresses unless the line says otherwise.

| Step | Method | Needs | Cost per found email |
|---|---|---|---|
| 1 | Published address on the company site, or the domain's proven pattern from any verified address you hold | Name and domain | About $0.001 a company for the page read, plus 1 check ($0.0039) |
| 2 | Pattern guesses checked with MillionVerifier: first, first.last, firstlast, flast, first.l | First name; full last name for three of the five patterns | $0.0039 a check; 2 to 3 checks a person: $0.01 to $0.03 per verified lead |
| 3 | Icypeas | First name and domain; last name optional | $0.019 (Basic $19 for 1,000) to $0.039 (Premium $39 at 2,000 lookups a month). Credits never expire (vendor, 17 Nov 2026) |
| 4 | Prospeo | Full name, or a LinkedIn URL | $0.049 (Starter $49 for 2,000 credits). Credits expire monthly. Free re-lookup of the same record within 90 days |
| 5 | BetterContact (itself a waterfall of 20+ providers, vendor reports) | Full name | $0.049 (Pro $49 for 1,000 credits) |
| 6 | LeadMagic | Full name, or a profile URL | $0.099 at 2,000 lookups a month; $0.02 at full use of Essential $99 for 5,000. No free credits |
| 7 | Findymail | Full name, or a LinkedIn URL | $0.099 at 2,000 lookups a month; $0.02 at full use of $99 for 5,000. Basic $49 for 1,000 (17 Nov 2026). 10 free credits |
| 8 | Apollo reveal | Full name and domain | 1 credit: $0.026 on Basic ($65 for 2,500), $0.20 on top-up credits. Charged on a match even without an email |

Optional: a routed finder gateway (one is Treg) sends a full name and domain to many providers. It charges per hit,
$0.00095 to $0.2178 by provider in its 2 Dec 2026 catalogue. If you use one, put it after Icypeas with a daily cap.

Why this order:

- Steps 1 and 2 cost almost nothing. Pattern guesses alone verified about 27% of named buyers in one operator's
  test. They find the most at small companies, where first@domain is common.
- Icypeas comes first among paid steps because it accepts a first name alone. It works on rows where the free
  people search masked the last name. It is also the cheapest per found email address.
- Prospeo, BetterContact, LeadMagic and Findymail need full names. Their order is by entry price. If most of your
  rows carry full names, move Findymail up. It had the highest coverage in most published tests.
- Apollo reveal is last. It charges on a match even when no email address comes back, and its top-up credits cost
  the most.

Change the order in `config.json` (`waterfall.paid_order`). Turn a vendor off with `waterfall.off`. Leave
`paid_enabled` false until the free steps are tuned.

## Step 1: published email address and proven pattern

1. Read the team, about and contact pages once per company (doc 04).
2. Keep any email address at the company's own domain that belongs to a named buyer.
3. Learn the pattern from any verified email address you hold at that domain: past campaigns, your CRM, the verify
   ledger. `waterfall.learn_pattern(email, first, last)` returns the pattern name.
4. Store patterns per domain (`state/patterns.json`). The next buyer at that company costs one verifier check.

Prove a pattern on the company's own site or with a verified email address. Do not take it from a single directory
site. One directory gave wrong patterns for several firms in one operator's October 2026 build.

## Step 2: pattern guesses

Order: the proven pattern first, then first, first.last, firstlast, flast, first.l. Stop at the first "ok".

| Verifier answer | Action |
|---|---|
| ok | Keep. Record the pattern for the domain |
| catch_all on the proven pattern | Keep in the catch-all lane (doc 06) |
| catch_all on any other guess | Stop guessing at this domain. Every guess would pass. Mark the domain catch-all and go to the paid steps |
| invalid | Next guess |
| unknown | Next guess (MillionVerifier does not charge for an unknown result) |

With only a masked last name, a name allows two guesses: first and first.l (the initial comes from the mask).

One operator's baseline (13 Oct 2026): first@domain alone, 283 verifier checks, 90 ok (32%), 85 catch-all, 105
invalid.
Across the full ledger of 6,355 results: 75% ok, 20% catch-all, 4% invalid, 1% unknown.

Test for catch-all at less cost: before you guess, verify one random local part at the domain (`x7q2k9@domain`). An
"ok" or "catch_all" on a random email address means the domain accepts everything. MillionVerifier does not charge
for unresolved catch-all answers (vendor pricing page, Oct 2026). The probe is free on catch-all domains and costs
one verifier check elsewhere.

### Lean mode

When credits are short, try first@domain at companies of 50 staff or fewer before any paid step. At small
companies the founder often uses the bare first name.

## Steps 3 to 8: paid finders

Rules every connector in `reference/finders.py` follows:

1. Run only when the key is set, the step is in `paid_order` and `paid_enabled` is true. The budget must allow it.
2. Skip a finder that needs a full last name when the row has only a mask. Count the skip.
3. Drop an answer at another domain (a former employer, a parent company).
4. Return an empty result on a miss, a reached cap, a missing key or an error. Do not raise into the engine run.
5. Send every found email address to the verifier. Keep "ok".
6. Keep "catch_all" only when the finder said verified and a catch-all check did not say undeliverable.
7. Count every call, every found email address and every verifier answer per vendor.

### Finder comparison

All pages read 25 October 2026 unless noted. "Competitor-run" marks a test published by a company that sells a
competing finder.

| Finder | First name only + domain | Pay only for found | Catch-all handling | Published tests |
|---|---|---|---|---|
| Icypeas | Yes (docs: either name field may be empty) | Yes | Catch-all verification on every plan; charging for it not stated | Anymail Finder (competitor-run, Jun 2026): 49.0% coverage, 99.1% accuracy, 0.5% false positives. OrbiSearch (Aug 2026): 60.4% live-verified |
| Prospeo | No | Yes; re-lookup free within 90 days | VERIFIED or CATCH_ALL status; `only_verified_email` flag | Anymail Finder: 45.2% coverage, 92.5% accuracy, 3.7% false positives |
| AI Ark | No direct name finder | 0.5 credit per profile even with no email | Emails checked by BounceBan (vendor) | None found |
| BetterContact | No | Vendor reports "only charged when valid" and no charge for catch-alls | Catch-all checks on Pro | Dropcontact (competitor-run, 2025): 41.9% found, 37.2% usable, 4.7% hard bounce |
| LeadMagic | No | Yes | Separate catch-all endpoint | Dropcontact: 22.6% found, 10.6% bounce |
| Findymail | Not documented | Yes | Own catch-all check; credits refunded when bounces pass 5% (vendor guarantee) | Anymail Finder: 70.9% coverage, 95.6% accuracy. Dropcontact: 39.9% found, 1.1% bounce |
| Apollo | No | No: a match costs a credit | Returns an email status | Anymail Finder: 68.1% coverage, 91.3% accuracy, 6.5% false positives. OrbiSearch: 71.5% live-verified |
| GetLeads | No | No on credit plans | Valid or catch-all; method not documented | None found |

Treat third-party claims as direction, then run your own pilot. Outbound operators self-reported these on X (Oct
2026). A waterfall across many providers lifted usable contacts from 1,200 to 3,600 of 4,000 targets. An AI Ark,
Icypeas, Prospeo chain found 85%+ against 50% to 60% for one tool.

## What to expect

One operator's numbers, October to December 2026, B2B companies of 8 to 500 staff:

- Free steps only: about 15 verified leads per 100 fit companies. About 40 more named buyers stay without a
  verified email address.
- A paid name route on the stuck rows: published find rates run 31.6% to 60.4%. The stuck rows are harder (many on
  catch-all domains), so plan on 35% to 50% through route B. That adds about 14 to 20 leads per 100 companies, a
  total of 29 to 35 (estimate).
- Second-pass pilot on 20 fit companies the free path left at 0: 5 got a verified founder email address.

## Pitfalls

- A paid step that never runs. The input check (a full last name) can block every row. Count runs per step in
  every log line. Read the count before you judge a vendor.
- A finder answer at another domain. Enforce a strict domain match.
- A catch-all answer on a guess. A catch-all answer does not prove the guess. Stop guessing at that domain.
- An empty vendor account. Some tools return "None Found" on every row when credits run out. It looks like bad
  data. Probe one known row before a bulk job.
- Retried POSTs. Some vendors charge again for a retried submit. The reference HTTP helper does not retry a POST on
  a 5xx.
- Credits that expire. Prospeo credits expire monthly. Icypeas credits do not (vendor pages). Match the plan to
  your monthly volume.
- A namesake on a first-name lookup. Keep the mask check and the verifier gate on route A.
- A quiet budget stop. At the verify budget limit, the waterfall returns "budget". Alert on it. Without the alert,
  the engine produces nothing and looks healthy.
