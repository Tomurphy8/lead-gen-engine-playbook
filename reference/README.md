# Reference code

Clean, generalized Python for the engine described in `docs/`. Standard library only (Python 3.10+). Every key
comes from an environment variable. Every paid call sits behind a daily cap, a monthly dollar cap and a kill
switch. Every command has a dry run.

This is a working skeleton. The parts that depend on your market (the fit check, team-page extraction, domain
resolution for funding headlines, your sequencer) are marked `TODO` with a description of what to plug in.

## Files

| File | What it does |
|---|---|
| `lead_engine.py` | Reads the queue, runs exclusions, the fit check, people, the waterfall and the keep rule; writes a CSV; uploads on `--upload` |
| `waterfall.py` | Published address, proven pattern, pattern guesses with MillionVerifier, then paid finders; catch-all handling; pattern memory |
| `verify.py` | MillionVerifier with OmniVerifier fallback, a hashed 14-day ledger, the keep rule, a CSV verifier CLI |
| `finders.py` | Icypeas, Prospeo, BetterContact, LeadMagic, Findymail and Apollo reveal connectors; strict domain match; never raise |
| `people.py` | Apollo free people search, team pages, Companies House officers, masked-name merge, the size-band pick |
| `exclusions.py` | Do-not-contact files, agency, investor and title rules, role mailboxes, sequencer dedupe, cooldown |
| `common.py` | Env keys, HTTP with retries and timeouts, redaction, atomic state, kill switch, budget guard, alerts, heartbeats |
| `sources/registers.py` | FCA, ESMA MiCA and FINTRAC new licences into the queue |
| `sources/ats_boards.py` | Greenhouse, Lever, Ashby, Workable, SmartRecruiters boards; Workable cross-company search |
| `sources/funding_feeds.py` | Free funding RSS feeds; pre-seed to Series B in the last 14 days |
| `sources/exa_source.py` | Exa company search by ICP description and lookalikes of a seed company, under a dollar cap |
| `deploy/` | crontab, systemd service and timer, health check |
| `tests/test_engine.py` | 19 offline tests: patterns, keep rule, waterfall order, catch-all, caps, exclusions, size bands |

## First run

```bash
cd reference
cp .env.example .env && chmod 600 .env        # add only the keys you have
cp config.example.json config.json             # write your ICP, bands and caps
mkdir -p data state out logs && chmod 700 data state out logs
python3 -m unittest discover -s tests          # expect: OK
python3 lead_engine.py status                  # which keys are set, queue size, budget
python3 -m sources.registers --days 30 --dry-run
python3 -m sources.funding_feeds --dry-run
python3 lead_engine.py run --dry-run --max 10
```

Expected from `status` on a fresh install: `kill_switch: False`, `queue_rows: 0`, every key `missing` except the
ones you added, `paid_steps_enabled: False`.

## Safety defaults

- `paid_enabled` is `false` in the example config. The waterfall stops after the free steps until you turn it on.
- `--dry-run` sends no paid call, no verifier call and no upload, and writes no state. It still reads free public
  pages (registers, feeds) and, when the key is set, Apollo's free people search.
- `touch data/lead_engine.off` stops the engine. `touch data/all.off` stops every job.
- Output CSVs and state files are written with mode 600.
