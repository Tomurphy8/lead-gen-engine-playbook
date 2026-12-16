---
name: data-vendor-pilot
description: Test a new data, finder or verifier API key on the same day it arrives, on the pipeline's own failures, inside the free or trial credit, then wire the winner into the engine behind a daily cap, a budget record and an off file. Use for "we got a key for X", "test this vendor", "is this data tool worth it", "pilot", "trial credits", or before any data tool purchase.
---

# Data Vendor Pilot

A vendor's demo shows its best rows. This skill tests the vendor on the rows your engine failed on, measures only
verified addresses, and turns the result into a cost-per-verified-lead number someone can approve or reject.

## When to Use
- A new key arrives in `.env` (a trial, a free tier, a sales demo account).
- Someone proposes a data tool purchase.
- A current vendor's yield drops and you want to compare.

## Quick Reference
| Rule | Detail |
|---|---|
| Test set | Fit companies the engine checked and kept 0 leads from, in the last 30 days |
| Success measure | An address that MillionVerifier returns as "ok" (or catch-all on a proven pattern) |
| Sample | 20 companies a route at first; 100 before any purchase |
| Spend | Free or trial credit only, until a person approves a cost table |
| Output | A table: route, companies, people found, addresses found, verified ok, credits used, cost per verified lead |
| Wiring | Behind `budgets.daily_calls`, `budgets.daily_usd`, a `data/<route>.off` file and a config key |

One operator's result (Nov 2026): a pilot of a first-name finder route on 20 failed companies produced 5 verified
leads. A lookalike vendor returned 44% fit companies against 27% for a keyword search on the same ICP.

## Procedure
1. Read the logs first. Find where the engine loses companies: no named buyer, masked last name, all guesses
   invalid, catch-all. Pick the failure the vendor claims to fix.
2. Read the vendor docs: endpoint, auth header, rate limits, what costs a credit (found only, or every call), what a
   miss returns. Write them into `docs/09-api-setup.md` format.
3. Probe one known row to confirm the key works and the account has credit. An empty account can return "not found"
   for every row.
4. Build the test set from the failure you picked: 20 companies, with the inputs the vendor needs (domain, first
   name, full name, LinkedIn URL).
5. Run each route (for example: full name route, first name route, people search plus finder). Count people found,
   addresses found, and verified ok after your own verifier.
6. Compute cost per verified lead at the plan price you would buy, not the trial.
7. Compare against your current best use of the same money (more verifier checks, another finder, a company source).
8. If it wins: wire it behind a daily cap set from the trial credit, a budget record, an off file and a config key.
   Run a second pass paced to the tightest cap.
9. Write a weekly report for 2 to 4 weeks: calls, found, verified ok, spend, cost per verified lead.
10. For a purchase: write an itemised cost table (one-time, monthly, renewal, first invoice) and stop for the budget
    owner's yes. The budget owner creates the account.

## Pitfalls
- Testing on easy rows. Rows your engine already solves make every vendor look good.
- Counting the vendor's "valid" label as success. Re-verify with your own verifier.
- A finder answer at another domain (an old employer). Enforce a strict domain match.
- A route that cannot run on your data. A full-name finder never runs on masked last names; count skips.
- Retried POSTs charged twice on async vendors. Do not retry a paid POST on a 5xx.
- Credits that expire at renewal make a large plan look cheap per credit.
- A pace that ignores the cap: rows that reach a capped step after the cap is used up lose their one try.

## Verification
- The result table exists with every column filled and the run date.
- Every "verified ok" in the table has a verifier result in the ledger.
- The wired route shows in `lead_engine.py status` with its cap, and its off file stops it in a dry run.
- No purchase happened without the cost table and a recorded yes.
