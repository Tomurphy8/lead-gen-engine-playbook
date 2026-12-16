# 06 Verification

You get a verifier result and a date on every email address that leaves the engine. The verify step checks each
email address, keeps a catch-all only under the keep rule and verifies again after 14 days.

## The verifiers

Prices read 25 October 2026. Check the vendor page before you buy.

| Tool | Price | Role in the engine |
|---|---|---|
| MillionVerifier | $39 per 10,000 checks ($0.0039 a check). Unknown and unresolved catch-all results are not charged (vendor) | First verifier check on every email address. Cheap enough to run inside the guess loop |
| OmniVerifier | $31 per 10,000; $49 a month for 50,000. Catch-all pricing unclear on the site | Fallback when MillionVerifier answers unknown; a catch-all pass for high-value rows |
| BounceBan | Third-party: $34 per 10,000; single checks free | Catch-all checker |
| Scrubby | Starter $47 a month for 6,000 credits; 3 credits a deep check; 200 free credits | Catch-all checker for top companies |
| Hunter | Free 50 credits a month; Starter £41 a month | Catch-all checks on a handful of top companies |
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
2. Keep "catch_all" only under one of the three conditions below.
3. Drop everything else.
4. Send kept catch-alls in their own campaign. Their bounce rate then cannot hurt the main campaign's inboxes.

A "catch_all" result stays when one of these holds:

- The email address is on the domain's proven pattern. A verified email address at that domain used the same pattern.
- A paid finder said the email address was verified, and no catch-all check said undeliverable.
- A catch-all checker said deliverable.

About 20% of one operator's verifier results were catch-all (6,355 results, Oct 2026). The rows the free path
misses hold more of them. Run a catch-all checker on those rows to decide whether a paid finder is worth the call.

## The ledger

The ledger stops you from paying twice for the same email address. `verify.py` keeps it in
`state/verify_ledger.json`, keyed by a SHA-256 hash of the email address. Each row holds the result, the date and the
verifier. Because of the hash, a copied state folder holds no list of email addresses.

- Reuse a result younger than 14 days at no charge (`verify.reuse_days`).
- Re-verify anything older than 14 days before upload, and again before send if it waited.
- Keep the ledger when you redeploy. It is your record of what you verified and when.

## Decay and the 14-day rule

People leave jobs every week, so a list verified in January has lost email addresses by April. One operator's
measurements, October to December 2026:

- 7.3% of verified email addresses failed the same verifier 80 days later (n=4,803).
- A second verifier found 118 of 520 unsent leads invalid on one old segment.
- Old bulk lists bounced 3.7% to 5.2% when sent without fresh verification.

## Numbers to watch

| Number | Target | Action when missed |
|---|---|---|
| Bounce rate per campaign, 48 hours after the first sends | Under 2% | Pause the campaign. Re-verify its waiting leads. Check the catch-all share |
| Catch-all share of kept rows | Know it per segment | Move catch-alls to their own campaign; add a catch-all checker if the share is high |
| Verifier checks per verified lead on the guess step | 2 to 3 | Above 3: pattern memory is not saving, or guesses run on catch-all domains |
| Unknown share | Under 2% | Above: route unknowns to the fallback verifier |
| Verifier balance | Above your weekly use | Alert below a floor (`deploy/health_check.py`) |

## Commands

Code: `reference/verify.py`.

```bash
python3 verify.py credits                                      # MillionVerifier balance, no charge
python3 verify.py file out/leads-2026-12-01.csv --dry-run      # counts what would be checked
python3 verify.py file out/leads-2026-12-01.csv --max-checks 500
```

The file command prints a summary such as `{'rows': 412, 'checks': 380, 'stats': {...}, 'out':
'out/leads-2026-12-01.verified.csv'}`. The new file adds the columns `verify_result`, `verified_at`, `keep` and `lane`.

## Pitfalls

- Treat a catch-all as "no information" unless the keep rule applies.
- Balances run out without warning. One operator held a fraction of the credits they expected on a verifier
  account. Read the balance from the API before a bulk job.
- Cloud hosts block port 25, so self-hosted SMTP checks do not work there. Use an API verifier.
- Put counts in alerts. Never log email addresses.
