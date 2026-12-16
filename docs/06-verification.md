# 06 Verification

Every address leaves the engine with a verifier result and a date. This doc covers which verifiers to use, the keep
rule, catch-all handling, re-verification before send, and the numbers to watch.

Code: `reference/verify.py`.

## The verifiers

Prices read 25 October 2026. Check the vendor page before you buy.

| Tool | Price | Role in the engine |
|---|---|---|
| MillionVerifier | $39 per 10,000 checks ($0.0039 a check). Unknown and unresolved catch-all results are not charged (vendor) | First check on every address. Cheap enough to run inside the guess loop |
| OmniVerifier | $31 per 10,000; $49 a month for 50,000. Catch-all pricing unclear on the site | Fallback when MillionVerifier answers unknown; a catch-all pass for high-value rows |
| BounceBan | Third-party: $34 per 10,000; single checks free | Catch-all checker |
| Scrubby | Starter $47 a month for 6,000 credits; 3 credits a deep check; 200 free credits | Catch-all checker for top accounts |
| Hunter | Free 50 credits a month; Starter £41 a month | Catch-all checks on a handful of top accounts |
| Self-hosted SMTP checkers (Reacher and others) | Free software; Reacher SaaS €69 per 10,000 | Need outbound port 25, which most cloud hosts block. Probing from your own IPs risks blocklists. Revisit above about 10,000 checks a month |

## Result values

MillionVerifier answers with a `result` field:

| Result | Meaning | Engine action |
|---|---|---|
| ok | The mailbox exists and accepts mail | Keep, main lane |
| catch_all | The domain accepts every address, so the check cannot tell | Keep rule below |
| unknown | The server did not give an answer | Try OmniVerifier; drop if still unknown |
| invalid | The mailbox does not exist | Drop. In the guess loop, try the next pattern |
| disposable | A throwaway mailbox service | Drop |
| error | The call failed | Retry later; never count it as "no" |

## The keep rule

```python
keep("ok")                                      # True, main lane
keep("catch_all", on_proven_pattern=True)       # True, catch-all lane
keep("catch_all", finder_verified=True)         # True, catch-all lane (unless a catch-all check said undeliverable)
keep("catch_all")                               # False
keep(anything_else)                             # False
```

1. Keep "ok".
2. Keep "catch_all" only when one of these holds:
   - the address sits on the domain's proven pattern (a verified address at that domain used the same pattern);
   - a finder said the address was verified, and no catch-all check said undeliverable;
   - a catch-all checker said deliverable.
3. Drop everything else.
4. Send kept catch-alls in their own campaign, so their bounce rate cannot hurt the main campaign's inboxes.

About 20% of one operator's verifier results were catch-all (6,355 results, Oct 2026). The rows the free path
misses hold more of them. A catch-all checker on those rows decides whether a paid finder is worth calling.

## The ledger

`verify.py` keeps a ledger in `state/verify_ledger.json`, keyed by a SHA-256 hash of the address, with the
result, the date and the verifier. The hash means a copied state folder does not hand over an address list.

- Reuse a result younger than 14 days at no charge (`verify.reuse_days`).
- Re-verify anything older than 14 days before upload, and again before send if it waited.
- Keep the ledger when you redeploy: it is your record of what you checked and when.

## Decay: why the 14-day rule exists

One operator's measurements, October to December 2026:

- 7.3% of verified addresses failed the same verifier 80 days later (n=4,803).
- A second verifier found 118 of 520 unsent leads invalid on one old segment.
- Old bulk lists bounced 3.7% to 5.2% when sent without fresh verification.

People leave jobs every week, so a list verified in January has lost addresses by April.

## Numbers to watch

| Number | Target | Action when missed |
|---|---|---|
| Bounce rate per campaign, 48 hours after the first sends | Under 2% | Pause the campaign. Re-verify its waiting leads. Check the catch-all share |
| Catch-all share of kept rows | Know it per segment | Move catch-alls to their own campaign; add a catch-all checker if the share is high |
| Checks per verified lead on the guess step | 2 to 3 | Above 3: pattern memory is not saving, or guesses run on catch-all domains |
| Unknown share | Under 2% | Above: route unknowns to the fallback verifier |
| Verifier balance | Above your weekly use | Alert below a floor (`deploy/health_check.py`) |

## Commands

```bash
python3 verify.py credits                                      # MillionVerifier balance, no charge
python3 verify.py file out/leads-2026-12-01.csv --dry-run      # counts what would be checked
python3 verify.py file out/leads-2026-12-01.csv --max-checks 500
```

Expected output of the file command: a summary such as `{'rows': 412, 'checks': 380, 'stats': {...}, 'out':
'out/leads-2026-12-01.verified.csv'}`. The new file adds `verify_result`, `verified_at`, `keep` and `lane`.

## Pitfalls

- A catch-all is not a pass. Treat it as "no information" unless the keep rule applies.
- Balances run out without warning. One operator held a fraction of the credits they expected on a verifier
  account. Read the balance from the API before a bulk job.
- A verifier answer older than 14 days is history. Re-check before send.
- Port 25: cloud hosts block it, so self-hosted SMTP checks do not work there. Use an API verifier.
- Never log addresses in alerts. Send counts.
