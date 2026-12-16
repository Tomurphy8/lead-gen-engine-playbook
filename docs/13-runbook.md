# 13 Runbook

You get a working engine after one day of setup and 14 to 21 days of inbox warm-up. After that, the routine takes
about 15 minutes a day, 1 hour a week and 2 hours a month.

## Start with the free layers

Start with the free layers: registers, ATS boards, funding feeds, Apollo free people search and pattern guesses with
MillionVerifier. The budget is one MillionVerifier pack. Read the counts per step after the first runs. Add a paid
finder only after the counts show where the free path stops. `skills/data-vendor-pilot` gives the test.

## Day-one setup checklist

Plan about one working day for steps 1 to 14, then 14 to 21 days of inbox warm-up before cold sends.

1. Write the ICP cell: segment, persona, countries, size band (8 to 500 staff), offer, target campaign. One line.
2. Write the exclusion files (doc 08): do-not-contact companies and people, customers and open deals, partners,
   investors, competitors. One domain or company a line. Store them in `data/`.
3. Buy sending domains that look like your brand (not your main domain). Set SPF, DKIM and DMARC at your DNS
   provider. Point each domain's website at your main site.
4. Create inboxes (2 to 3 a domain) and connect them to the sequencer. Start warm-up. Sends begin after 14 to 21
   days.
5. Create a small Linux server and a service user (doc 11, Install).
6. Clone your private fork and copy `reference/` into `/opt/lead-engine`. Run the tests:
   `python3 -m unittest discover -s tests`. Expect "OK".
7. Copy `.env.example` to `.env` and set mode 600. Add the starter keys: MillionVerifier, Apollo (free plan), Exa
   (free tier), Telegram or Slack, the sequencer. The budget owner creates each vendor account.
8. Run each test call in doc 09 for the keys you hold. Fix any key that fails.
9. Copy `config.example.json` to `config.json`. Set `icp`, `people.bands` and `budgets` (start at
   `monthly_usd_total: 150`). Set the exclusion file paths. Set `sequencer.campaign_id` and
   `sequencer.catch_all_campaign_id` to draft campaigns. Leave `waterfall.paid_enabled` false.
10. Run `python3 lead_engine.py status`. Expect every key you added to show "set".
11. Run each free source once as a dry run. Then run them live.
    - `python3 -m sources.registers --dry-run`
    - `python3 -m sources.funding_feeds --dry-run`
    - `python3 -m sources.exa_source --dry-run`
    - `python3 -m sources.ats_boards --boards data/ats_boards.csv --dry-run`
12. Run `python3 lead_engine.py run --dry-run --max 20`. Read the plan. Then run live with `--max 10 --free-only`
    and no `--upload`. Open `out/leads-<date>.csv` and spot-check 5 rows by hand.
13. Install the crontab (doc 11) with `--upload` removed from the engine line until the campaign is ready. Install
    the health check. Send a test alert.
14. Write the copy. Score it with `skills/cold-email-checklist`. Load it into the draft campaign. Use these
    campaign settings: plain text, tracking off, stop on reply, daily cap per inbox 15.
15. After warm-up: run the upload review (doc 11, reviewer step). A person starts the campaign.
16. Add `--upload` back to the engine cron line.

## Jobs you add to the reference code

Write these five jobs yourself. The crontab example names them. Each job depends on your own sequencer, CRM or
sources, so the repo does not ship them.

| Job | What it does |
|---|---|
| `sources/events.py` | Reads sponsor and exhibitor pages of the events in your market; enqueues companies with `kind: event` |
| `reverify.py` | Re-verifies kept leads older than 14 days that have not uploaded yet; drops the ones that fail |
| `rescue.py` | Picks fit companies that ended with 0 leads and runs the next paid route on them, inside its cap |
| `fill_qa.py` | Before sends: checks every lead in the live campaigns for empty or broken merge fields; pauses those leads |
| `targeting_review.py` | Builds the weekly targeting table from sequencer exports (`skills/targeting-review`) |

## Daily routine (about 15 minutes)

1. Read the health alerts. No alert means every job wrote its heartbeat.
2. Read the last engine summary line: queue size, kept leads, exclusion hits by layer, spend today.
3. Read new replies and sort each one. Answer interested replies the same day. Add "remove me" replies to
   suppression at once (doc 08).
4. Check bounces per campaign. If bounces pass 2%, pause the campaign, re-verify its waiting leads and find the
   source.
5. Check the leads waiting per campaign. Keep at least 3 days of sends ready.

## Weekly routine (about 1 hour, Monday)

1. Run the targeting review. Approve or reject its changes.
2. Read the sources: rows per source this week, signals per kind. A source with 0 rows for a week is broken.
3. Read the waterfall counts per step: how many rows reached each paid step, how many it found, how many skipped.
   A step that never runs needs a fix (doc 05).
4. Read spend per vendor against the monthly cap; read vendor balances.
5. Check inbox health: each inbox's sends, bounces, warm-up score. Rest any inbox with problems.
6. Judge copy versions that reached about 1,000 people. Retire the weakest, write one new version.
7. Commit config changes with a note of the numbers behind them.

## Monthly routine (about 2 hours)

1. Re-read vendor pricing pages; update doc 10 with the read date.
2. Compute cost per verified lead and cost per meeting for the month.
3. Run the retention job. It deletes buyer data past your retention period and keeps the suppression list.
4. Review the exclusion files with sales and leadership: new customers, partners, competitors.
5. Rotate any key that appeared anywhere it should not. Review who holds access to the server and the sequencer.
6. Run the coverage check for each live segment. Pick the next layer to add.
7. Read the skills' Pitfalls sections and add what this month taught.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Engine run ends with 0 leads | Empty queue, all companies excluded, or fit check failing | Read the summary counts per step; run `--dry-run --max 5` and read each line |
| HTTP 422 from Apollo | Out of credits | Read the usage page; lower the job's `--max` or wait for renewal |
| HTTP 402 from Exa or Findymail | Out of credits | Top up after approval, or let the daily cap stop the job |
| HTTP 429 | Rate limit | `common.http` retries with backoff; lower the job's thread count |
| Every finder result is "not found" | Empty account or wrong key | Probe one known row (doc 09 test call) |
| A paid step shows 0 calls for days | Its inputs never reach it (masked last names) or `paid_enabled` false | Check the step's skip count; fill full names (doc 04) |
| Many catch-all results | Domains that accept all mail | Keep only the proven-pattern rule; send catch-alls in their own campaign; add a catch-all checker |
| Bounces above 2% | Old verify results, catch-alls in the main campaign, a bad source | Pause; re-verify; check `email_source` on the bounced rows |
| Duplicate leads in the sequencer | Stale campaign-domain file, or a re-run import | Rebuild the domain set from the sequencer before each upload; dedupe before upload |
| A customer got a cold email | Customer file out of date | Add the CRM export to the daily job; apologise; add the domain to do-not-contact |
| A source returns 0 rows | File moved, format changed, server IP blocked | Fetch the source by hand from the server; update the URL or parser |
| No alerts arrive | Alert env vars missing or wrong | Run the Telegram or Slack test call in doc 09 |
| Health check says heartbeat stale | Job crashed or cron line removed | Read the job log; run the drift check on the crontab |
| Spend alert at 80% | A cap too high or a loop | Read spend per vendor; touch the route's off file; lower the cap |
| A cron job never started | Lock file held by a hung run | Find the process; stop it; check the log for the hang |
| Model fit check says "not fit" for everything | Empty model answers read as "no" | Treat empty answers as errors; check model credit |
