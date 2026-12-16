# 11 Automation and agents

The engine earns its keep when it runs every day without anyone starting it. This doc covers running it as a cron
service on a small Linux server, with caps, kill switches, dry runs and health alerts, and how Claude Code agents do
the daily work around it, with a reviewer step before any spend or send.

## Part 1: the server

### What you need

- A small Linux VPS: 1 vCPU and 1 to 2 GB of memory runs every job in this repo. One operator's homepage scan ran
  about 29 companies a minute on 1 CPU with 5 threads.
- Python 3.10 or later. The reference code uses the standard library only.
- Outbound HTTPS. Outbound port 25 is blocked at most cloud hosts, so use API verifiers.
- A non-root service user.

### Install

```bash
sudo useradd --system --create-home --home-dir /opt/lead-engine --shell /bin/bash leadengine
sudo -u leadengine git clone <your private fork> /opt/lead-engine/src
sudo -u leadengine bash -c 'cd /opt/lead-engine && cp -r src/reference/* . && cp src/reference/.env.example .env'
sudo -u leadengine bash -c 'cd /opt/lead-engine && chmod 600 .env && mkdir -p data state out logs && chmod 700 data state out logs'
sudo -u leadengine bash -c 'cd /opt/lead-engine && python3 -m unittest discover -s tests'
```

Edit `/opt/lead-engine/.env` with the keys you hold and `/opt/lead-engine/config.json` from `config.example.json`.

### Schedule: cron or systemd

Cron is simpler and keeps the whole schedule in one file. `reference/deploy/crontab.example` holds every job with a
lock (`flock -n`) so two runs never overlap, and its own log file.

```bash
sudo -u leadengine crontab /opt/lead-engine/deploy/crontab.example
sudo -u leadengine crontab -l
```

systemd gives you journald logs, hardening and catch-up after downtime. `reference/deploy/lead-engine.service` and
`lead-engine.timer` run the engine every 4 hours.

```bash
sudo cp /opt/lead-engine/deploy/lead-engine.{service,timer} /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now lead-engine.timer
systemctl list-timers lead-engine.timer
journalctl -u lead-engine.service --since today
```

Keep the crontab or unit files in git. Treat the file in git as the source of truth, and check the live schedule
against it daily (a drift check), because hand edits on the server get lost.

### Logs

Each job appends to `logs/<job>.log`. Rotate them weekly:

```
/opt/lead-engine/logs/*.log {
    weekly
    rotate 8
    compress
    missingok
    notifempty
    copytruncate
}
```

Every engine run prints one summary line with counts per step (queue, exclusions by reason, fit, people, waterfall
step results, verifier results, budget). That line is how you find leaks.

### The kill switch

```bash
touch /opt/lead-engine/data/lead_engine.off     # stops the engine before its next step
touch /opt/lead-engine/data/all.off             # stops every job
rm /opt/lead-engine/data/lead_engine.off        # resume
```

Each job checks its own off file and `all.off` at start. Per-route off files (for example
`data/icypeas_first_name.off`) let you stop one paid route and keep the rest. The health check alerts when an off
file has been on for more than 24 hours.

### Budget caps

Three layers in `config.json`:

| Cap | Example | What it stops |
|---|---|---|
| `budgets.daily_calls` per vendor | Icypeas 30, Findymail 20 | A loop that calls a vendor thousands of times |
| `budgets.daily_usd` per vendor | Exa $0.25, MillionVerifier $3 | A slow leak that burns the month in a week |
| `budgets.monthly_usd_total` | $150 | Total spend across vendors |

Rules:

1. Price each call at its worst case before it runs (for a per-record vendor, `max_records`). Refuse the call when
   it would pass a cap.
2. Count every returned row after the call.
3. Set the daily cap of a paid route from its free or trial credit first. Raise it only after a pilot shows yield.
4. Pace a job to its tightest cap. If one vendor allows 10 calls a day and a third of rows stop before that step,
   queue about 15 rows a day. A row that misses its paid step because the cap was used up has lost its one try.

### Dry runs

Every job has `--dry-run`. A dry run makes no paid call, no verifier call and no upload, and writes no state. It
prints what it would do. Run a dry run after every deploy and every config change, then a live run with a small
`--max`.

### Health alerts

`reference/deploy/health_check.py` runs every 30 minutes and once a day with `--daily`. It sends one line to
Telegram or Slack when:

- a job's heartbeat is older than its window (it stopped, or fails before the end);
- an off file has been on for more than 24 hours;
- "Traceback" or HTTP 4xx and 5xx counts rose in a log since yesterday (a silent failure);
- the month's spend passed 80% of the cap;
- the MillionVerifier balance fell under a floor.

Alerts carry job names and counts. No names, no addresses, no keys.

### Deploys

1. Deploy only committed code from your main branch.
2. Run the tests on the server before the new files go live; refuse the deploy if they fail.
3. Run a dry run of each changed job.
4. Install the crontab from git, then run the drift check.

### Operating tips from live runs

- A long job started over SSH dies when the connection drops (about 60 seconds of silence in one setup). Start it
  detached: `(setsid nohup python3 job.py run > logs/job.out 2>&1 < /dev/null &)`.
- `pkill -f "job.py"` inside `ssh host '...'` also kills that SSH shell, because its own command line holds the
  name. Write the pattern as `"[j]ob.py"`.
- Two writers on one state file lose updates. Use a lock for every job that writes a shared store, and keep a
  scheduled run later than any long first run.
- An empty model answer is an error. Retry, then raise. Never read it as "no".
- Some feeds block data-centre IP ranges. Test every source from the server, not your laptop.

## Part 2: Claude Code agents

The cron jobs move data. Agents do the work that needs judgement: research, list builds, copy, vendor tests,
reviews, and the weekly decisions. The pattern that works is one orchestrator session, one task per subagent, and a
reviewer before anything that spends money or sends email.

### Roles

| Role | Does | Never does |
|---|---|---|
| Orchestrator (your main session) | Reads status, plans the day, assigns subagents, assembles results, asks the person for decisions | Reads huge vendor answers into its own context |
| Research subagent | Reads vendor docs, register files, a segment's public pages; writes a short sourced note to disk | Calls paid APIs |
| Build subagent | Runs a list build: sources, merge, exclusions, fit check, waterfall in dry run; writes CSVs and a README with counts | Uploads, buys, or turns on a paid step |
| Pilot subagent | Tests a new vendor key on the pipeline's own failures (`skills/data-vendor-pilot`) | Spends past the trial credit |
| Reviewer subagent | Checks a proposed spend, upload or copy against written rules and returns pass or fail with reasons | Fixes the thing it reviews |
| The person | Approves purchases, new copy and campaigns, paid steps, new sources with unclear rights, deletes | |

### Why subagents

- Vendor answers and register files are large. A subagent reads them, writes JSON to disk and returns counts, so the
  orchestrator's context stays small.
- A subagent with one task and a written brief is easier to check than one long session.
- A reviewer that did not do the work catches what the builder missed.

### The reviewer step

Nothing spends or sends until a reviewer passes it. Give the reviewer the artefact and the rules, not your
conclusion.

| Before | The reviewer checks | Pass when |
|---|---|---|
| A purchase | The itemised cost table (one-time, monthly, renewal, first invoice), the pilot result that justifies it, an owned tool that already covers it | Every line has a source and a read date; the pilot shows yield above zero |
| Turning on a paid step | The log count of how often the step would run, the daily cap, the off file | Cap and off file exist; the inputs the step needs are present on real rows |
| An upload | Exclusion hits by layer, verify dates, catch-all lane, a random sample of 5 rows | 0 exclusion hits; every verify date within 14 days; spot checks show the person is at the company, the title is a buyer, the domain is the company's own |
| New copy | The cold email checklist score (`skills/cold-email-checklist`), banned words, merge field fill rates | 8 of 10 points; every variable filled for every lead, or a fallback |
| A new campaign | Settings (draft status, plain text, tracking off, stop on reply, daily caps), inboxes warmed 14+ days | All settings match the checklist; the person gives the go |

### A daily routine run by agents

1. Morning (orchestrator): run `python3 lead_engine.py status` and `python3 deploy/health_check.py --daily
   --dry-run` on the server; read the last engine summary lines. Report counts and any alert in five lines.
2. If a source shows zero rows for two days, assign a research subagent to find out why (file moved, block, format
   change).
3. If the queue is short, assign a build subagent to run the next layer in the coverage plan (doc 03) as a dry run.
4. Reply triage: an agent classifies new replies (interested, not now, wrong person, objection, out of office,
   remove me), drafts answers for interested ones, and alerts the person within minutes. Remove-me replies go to
   suppression at once. The person sends or approves each answer.
5. End of day: one log line with counts (companies checked, leads kept, spend), committed to the build folder.

### Weekly and monthly agent work

- Monday: run the targeting review (`skills/targeting-review`). The agent recommends; the person changes allocation.
- Weekly: vendor balance check; re-verify waiting leads older than 14 days; second-pass report.
- Monthly: re-read vendor pricing pages and update `docs/10-pricing.md`; retention delete job; exclusion list
  review.

### Running agents on a schedule

Two options:

- Claude Code scheduled tasks or a cron line that runs Claude Code in non-interactive mode (`claude -p "<prompt>"`)
  with a restricted tool set. Give the scheduled agent read and dry-run commands only.
- Keep agents interactive and let cron do all unattended work. Agents read the results when a person starts a
  session.

Either way, the scheduled agent can prepare a decision (a cost table, a drafted campaign, a review) and stop. It
never completes a purchase, a send or a delete.

### A project CLAUDE.md for the engine

Put rules like these in the engine repo's `CLAUDE.md`, written as behaviour:

```markdown
## Lead engine rules
- Run every new or changed job with --dry-run first, then a live run with --max 10.
- Load exclusions through exclusions.Exclusions in every script. Rebuild sequencer domains before each upload.
- Print counts, never names or addresses. Read keys from .env; print "set" or "missing" only.
- Before any purchase, write an itemised cost table and stop for the budget owner's yes.
- Before any upload or new copy, run the reviewer subagent with the checklist in docs/11.
- Create campaigns as drafts. A person starts them.
- Record each build in its folder README: the cell line, counts per layer, coverage check output, cost per
  verified lead.
```

### Example prompts

Build a list (orchestrator to a build subagent):

```
Build a list for this cell: payments infrastructure, founder or head of sales, UK and Ireland, 8 to 250 staff,
offer = <your offer>. Use docs/03 layers, free layers first. Write raw/<layer>.csv files, merge by domain, run
exclusions and the fit check, run the waterfall with --dry-run. Write README.md with counts per layer and the
coverage check output. Do not upload, buy, or enable paid steps. Return the counts only.
```

Review an upload (orchestrator to a reviewer subagent):

```
Review out/leads-<date>.csv for upload. Rules: docs/08 exclusion layers (0 hits required), verify dates within 14
days, catch-all rows only in the catch-all lane, 5 random rows spot-checked against each company's own site.
Return PASS or FAIL with one line per finding. Do not edit the file.
```

Test a vendor (orchestrator to a pilot subagent):

```
A key for <vendor> is now in .env. Follow skills/data-vendor-pilot: read the log first, build the test set from
fit companies that ended with 0 leads, run each route on 20 companies inside the trial credit, count only
verified "ok" addresses. Write the result table. Do not raise caps or buy anything.
```
