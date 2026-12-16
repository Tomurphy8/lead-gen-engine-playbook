---
name: email-waterfall
description: Find and verify work email addresses for named buyers in cost order, stopping at the first verified address: published address, proven pattern, pattern guesses with MillionVerifier, then paid finders (Icypeas, Prospeo, BetterContact, LeadMagic, Findymail, Apollo reveal) behind caps. Use for "find emails for this list", "enrich these leads", "email waterfall", "the finder finds nothing", "catch-all", or "why did the paid step not run".
---

# Email Waterfall

Run the cheapest method first and stop at the first verified address. Every address from every step goes through
the verifier. Code: `reference/waterfall.py`, `reference/finders.py`, `reference/verify.py` in the
lead-gen-engine-playbook repo. Doc: `docs/05-email-waterfall.md`.

## When to Use
- A list of named buyers (first name, last name or masked last name, company domain) needs addresses.
- A paid finder step shows no results and the cause is unknown.
- Catch-all domains block a list.
- Choosing which finder to add next.

## Quick Reference
| Step | Method | Needs | Cost per found (read 25 Oct to 17 Nov 2026) |
|---|---|---|---|
| 1 | Published address or proven pattern | Name, domain | About $0.001 + 1 check |
| 2 | Guesses: first, first.last, firstlast, flast, first.l + MillionVerifier | First name (3 patterns need a last name) | $0.0039 a check, 2 to 3 checks a person |
| 3 | Icypeas | First name + domain | $0.019 to $0.039 |
| 4 | Prospeo | Full name | $0.049 |
| 5 | BetterContact | Full name | $0.049 |
| 6 | LeadMagic | Full name | $0.02 to $0.099 |
| 7 | Findymail | Full name | $0.02 to $0.099 |
| 8 | Apollo reveal | Full name | $0.026 to $0.20 a credit, charged on a match |

| Verifier answer on a guess | Action |
|---|---|
| ok | Keep; record the pattern for the domain |
| catch_all on the proven pattern | Keep in the catch-all lane |
| catch_all on another guess | Stop guessing at this domain; mark it catch-all |
| invalid, unknown | Next guess |

Commands (from the engine folder):
```
python3 lead_engine.py status                       # keys set or missing, budget today
python3 lead_engine.py run --dry-run --max 20       # prints the plan; no paid call, no verifier charge
python3 lead_engine.py run --max 20 --free-only     # steps 1 and 2 only
python3 lead_engine.py run --max 20 --paid          # paid steps inside the daily caps
python3 verify.py credits
```

## Procedure
1. Check keys and balances: `python3 lead_engine.py status`, `python3 verify.py credits`. Expect "set" for each
   key you hold and a credit number.
2. Load known patterns: for every verified address you already hold at a domain, record its pattern
   (`waterfall.learn_pattern`). The next person at that domain costs one check.
3. Run the free steps on the whole list (`--free-only`). Read the summary: guesses per result, domains marked
   catch-all, people with no verified address.
4. Count the misses by cause: no full last name, catch-all domain, all guesses invalid.
5. For rows with only a masked last name, fill the full name from team pages or registers first. Accept a name only
   when it fits the mask ("Gi***t" accepts "Gilbert").
6. Turn on paid steps in `config.json` (`waterfall.paid_enabled: true`) with daily caps set from free or trial
   credit. Order `waterfall.paid_order` by price and by the inputs your rows carry.
7. Run with `--paid` on a small `--max`. Read the per-vendor counts: called, found, skipped (no full last name),
   verified ok.
8. Keep only addresses that pass the keep rule. Write `email_source` on every row.

## Pitfalls
- A paid step that never runs. In one operator's system the paid finder ran 0 times in 40 runs because it required a
  full last name and the people source only gave masks. Count runs per step.
- A finder answer at another domain (former employer). Enforce a strict domain match.
- A catch-all answer on a guess says nothing about the guess. Stop guessing at that domain.
- An empty vendor account returns "None Found" on every row. Probe one known row first.
- Retried POSTs can be charged twice. Do not retry a paid POST on a 5xx.
- First-name-only lookups can return a namesake. Keep the mask check and the verifier gate.
- Never take a pattern from one directory site. Prove it on the company's own site or with a verified address.
- A reached verify budget returns "budget" quietly. Alert on it.

## Verification
- The run summary shows counts for every step, including skips.
- Every kept row has `email_source`, `verify_result` and `verified_at`.
- No kept row has a verifier result other than ok, or catch_all in the catch-all lane.
- Cost per verified lead per step is written in the build README.
- After sending, bounces stay under 2% per campaign.
