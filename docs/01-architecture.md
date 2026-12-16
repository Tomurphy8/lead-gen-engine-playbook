# 01 Architecture

This doc shows the engine as three diagrams: the full pipeline, the email waterfall, and the daily schedule. Then
it lists the data each stage reads and writes, and the design rules that keep the pipeline cheap and safe.

## The design rules

1. Run free layers first. Spend money only on a gap that a count has measured.
2. Put every source into one queue with one schema. The engine never cares where a company came from, but every
   output row records it.
3. Remove rows in cost order: exclusions and cooldowns (free), size band (free), fit check (a page read or a cheap
   model call), people search (free tier), then the email waterfall (verifier checks, then paid finders).
4. Take every fact in an email from a record with a date and a source URL. A model may judge fit. It writes no
   facts.
5. Verify every address before it leaves the engine, and again if it is older than 14 days at send time.
6. Give every job a dry run, a kill switch, a daily cap and a monthly dollar cap.
7. Log counts per step on every run. The counts show where the pipeline leaks.

## (a) The full pipeline

```mermaid
flowchart TB
    subgraph SRC[1. Company sources]
        direction LR
        S1[Apollo company search<br/>tags, size, country]
        S2[Licence registers<br/>FCA, EBA, ESMA, FINTRAC]
        S3[ATS job boards<br/>Greenhouse, Lever, Ashby, Workable]
        S4[Funding feeds<br/>RSS, SEC Form D]
        S5[Exa company search<br/>ICP text, lookalikes]
        S6[Events<br/>sponsors, exhibitors]
        S7[Own lists<br/>past campaigns, CRM]
    end
    SRC --> Q[(Queue<br/>one row per company<br/>kind, detail, date, source_url, expires)]
    Q --> E1{2. Exclusions<br/>do-not-contact, customers,<br/>partners, investors, competitors,<br/>agencies, in a campaign, cooldown}
    E1 -->|drop| LOG1[seen: excluded + reason]
    E1 -->|pass| SZ{3. Size band<br/>8 to 500 staff}
    SZ -->|outside| LOG2[seen: outside band]
    SZ -->|inside or unknown| FIT{4. Fit check<br/>homepage + ICP text}
    FIT -->|not fit| LOG3[seen: not fit + reason]
    FIT -->|fit| PPL[5. People sources<br/>Apollo free search, team pages,<br/>officer registers, paid people search]
    PPL --> PICK[6. Size-band pick<br/>founders under 50 staff,<br/>founder + sales leader to 250,<br/>sales leaders to 500]
    PICK --> WF[7. Email waterfall<br/>published, proven pattern, guesses,<br/>paid finders in cost order]
    WF --> VER{8. Verify and keep rule}
    VER -->|ok| E2{9. Email exclusions<br/>unsubscribed, role inbox,<br/>dedupe by email and domain}
    VER -->|catch-all on proven pattern| CAL[Catch-all lane]
    VER -->|invalid, unknown, other catch-all| LOG4[seen: 0 leads]
    E2 --> OUT[10. Output<br/>CSV with email_source,<br/>signal, opening line]
    CAL --> OUT
    OUT --> SEQ[11. Sequencer<br/>main campaign, catch-all campaign]
    SEQ --> REP[12. Reply handling<br/>interested, not now, wrong person,<br/>remove me, bounce]
    REP --> CRM[(13. CRM<br/>contacts, deals, suppression)]
    CRM -.customers, open deals, opt-outs.-> E1
    REP -.wrong person, find a new name.-> PPL
    REP -.not now, requeue in 90 days.-> Q
```

### What each stage reads and writes

| Stage | Reads | Writes | Code in `reference/` |
|---|---|---|---|
| 1 Sources | Public registers, ATS APIs, RSS, Exa, Apollo | `state/queue.jsonl` | `sources/*.py` |
| 2 Exclusions | `data/*.txt` lists, `state/contacted_domains.json`, sequencer domains | reason per dropped row | `exclusions.py` |
| 3 Size band | `employees` on the queue row, Apollo or homepage estimate | | `lead_engine.py` |
| 4 Fit check | Homepage text, `icp.description` | `state/seen.json` | `lead_engine.fit_check` (TODO: your model call) |
| 5 People | Apollo free search, team pages, registers | people per domain | `people.py` |
| 6 Pick | `people.bands` in config | 1 or 2 people per company | `people.pick_people` |
| 7 Waterfall | `state/patterns.json`, `state/catch_all_domains.json`, finder keys | updated pattern memory | `waterfall.py`, `finders.py` |
| 8 Verify | `state/verify_ledger.json` (hashed) | ledger rows | `verify.py` |
| 9 Email exclusions | unsubscribed list, role inbox rules | | `exclusions.py` |
| 10 Output | | `out/leads-<date>.csv` (mode 600) | `lead_engine.py` |
| 11 Sequencer | Smartlead API | leads in campaigns | `lead_engine.upload` |
| 12 Replies | Sequencer inbox or webhook | labels, CRM updates, suppression | yours (see doc 11) |
| 13 CRM | | contacts, deals, suppression export | yours |

### The queue row

Every source writes the same shape. This is what lets you add a source in an afternoon.

```json
{"company": "Example Payments Ltd", "domain": "example.com", "kind": "licence",
 "detail": "authorised as a UK payment institution on 01 Dec 2026", "date": "2026-12-01",
 "source_url": "https://register.fca.org.uk/s/firm?id=000000", "employees": 40,
 "expires": "2027-01-15", "tags": ["fca"]}
```

`kind` sets queue priority. The reference order is event, licence, hiring, fundraise, tech change, lookalike,
category, rescue. A signal expires after 45 days by default, because "you just got licensed" reads badly in
month four.

### The output row

| Column | Example | Why it is there |
|---|---|---|
| `email_source` | `pattern_guess`, `proven_pattern`, `icypeas`, `findymail` | Cost and quality per waterfall step |
| `verify_result`, `verified_at` | `ok`, `2026-12-01` | Re-verify anything older than 14 days at send |
| `lane` | `main` or `catch_all` | Catch-alls go to their own campaign |
| `signal_kind`, `signal_detail`, `signal_date`, `signal_url` | `licence`, ..., ..., ... | Every fact in the email traces to a record |
| `opening_line` | Built from the signal record by code | No model-written facts |
| `segment` | `payments-infrastructure` | One industry and one persona per campaign |

## (b) The email waterfall

```mermaid
flowchart TD
    START([Named buyer at a fit company<br/>first name, last name or masked last name, domain]) --> P1{Published address<br/>for this person on<br/>the company site?}
    P1 -->|yes| V1[Verify]
    V1 -->|ok| KEEP([Keep: main lane])
    V1 -->|not ok| P2
    P1 -->|no| P2{Domain has a<br/>proven pattern?}
    P2 -->|yes| G0[Build the address<br/>on the proven pattern]
    G0 --> V2[Verify]
    V2 -->|ok| KEEP
    V2 -->|catch_all| KEEPCA([Keep: catch-all lane])
    V2 -->|invalid or unknown| G1
    P2 -->|no| G1[Next guess in order:<br/>first, first.last, firstlast,<br/>flast, first.l]
    G1 --> V3[Verify]
    V3 -->|ok| LEARN[Record the pattern<br/>for the domain] --> KEEP
    V3 -->|catch_all| MARK[Mark the domain catch-all<br/>stop guessing] --> PAID
    V3 -->|invalid or unknown| MORE{More guesses<br/>this name allows?}
    MORE -->|yes| G1
    MORE -->|no| PAID{Paid steps on<br/>and budget left?}
    PAID -->|no| MISS([No lead: record why])
    PAID -->|yes| F1{Finder needs a full<br/>last name and we<br/>only have a mask?}
    F1 -->|yes| SKIP[Skip this finder] --> NEXT
    F1 -->|no| CALL[Call the finder<br/>strict domain match]
    CALL -->|found| V4[Verify again]
    V4 -->|ok| KEEP
    V4 -->|catch_all and finder said verified| KEEPCA
    V4 -->|other| NEXT{Next finder<br/>in cost order?}
    CALL -->|miss| NEXT
    NEXT -->|yes| F1
    NEXT -->|no| MISS
```

Stop at the first verified address. The order is cost order: a published address costs one check, a guess costs
about $0.0039, a paid finder costs $0.02 to $0.10 per found email (prices in doc 10). `docs/05-email-waterfall.md`
covers each step and its failure modes.

## (c) The daily schedule

All times UTC. Sources run before the engine, so each engine run sees fresh rows. Checks run before sends start
in your recipients' morning.

| Time | Job | Cost | Notes |
|---|---|---|---|
| 00:05 daily | Second pass on fit companies that ended with 0 leads | Capped paid calls | Pace it to the tightest vendor cap |
| 05:10 Mondays | Event sponsor and exhibitor lists | Free | Weekly is enough |
| 05:20 daily | Licence registers | Free | New authorisations in the last 14 days |
| 05:30 daily | Re-verify rows older than 14 days that are still waiting to send | Verifier checks | Drops decayed addresses |
| 05:40 daily | Fill check on merge fields for leads due today | Free | Pauses a lead whose variables are empty |
| 06:40 daily | ATS job boards | Free | GTM and SDR seats, oldest posting age |
| 06:45 daily | Lookalike source | Capped records | Seeds are your positive-reply companies |
| 06:50 daily | Exa search | $0.25 a day cap | ICP profiles and lookalikes |
| 06:55 daily | Funding feeds | Free | Pre-seed to Series B in 14 days |
| 07:10 daily | Log and health check | Free | Alerts on new errors, stale jobs, budget |
| Every 4 h at :40 | Lead engine full run | Verifier and capped finders | 50 to 60 companies a run |
| Every 30 min | Heartbeat check | Free | Alerts when a job misses its window |
| 07:30 Mondays | Targeting review | Free | Which segment earns more volume |
| Every 10 min | Reply watcher | Free | Routes interested replies to a person fast |

```mermaid
gantt
    title Daily jobs (UTC)
    dateFormat HH:mm
    axisFormat %H:%M
    section Sources
    Registers            :05:20, 10m
    ATS boards           :06:40, 10m
    Lookalikes           :06:45, 5m
    Exa search           :06:50, 5m
    Funding feeds        :06:55, 10m
    section Checks
    Re-verify            :05:30, 10m
    Fill check           :05:40, 10m
    Health and logs      :07:10, 5m
    section Engine
    Engine run           :00:40, 30m
    Engine run           :04:40, 30m
    Engine run           :08:40, 30m
    Engine run           :12:40, 30m
    Engine run           :16:40, 30m
    Engine run           :20:40, 30m
```

`reference/deploy/crontab.example` holds the same schedule as cron lines with locks.

## Where people stay in the loop

The engine runs unattended. A person still decides five things:

1. Every purchase: a plan, credits, a data list, more inboxes.
2. New copy and new campaigns before they go live.
3. Turning on a paid waterfall step.
4. Adding a source whose rights are unclear (a list somebody shared, an event guest list).
5. Any permanent delete in the sequencer or CRM.

`docs/11-automation-and-agents.md` shows how an agent prepares each decision and waits for the yes.
