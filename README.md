# Lead Gen Engine Playbook

A guide and template for a B2B lead generation engine that reaches a whole market. It finds companies with a
dated reason to buy, names the right buyer at each one, finds and verifies the email address through a waterfall
of sources, removes everyone you must not contact, and loads the rest into your sequencer with the signal that
justified the email.

The method comes from one operator's live system, run on a small Linux server from October to December 2026 for
B2B outbound into payments, fintech and software companies. This repo holds the method, the decisions behind it,
the vendor prices read at the time, reference code and Claude Code skills. It holds no lead data, no keys and no
client information.

## Who this is for

- Sales and SDR leaders who want more verified contacts per dollar and fewer bounces.
- RevOps and GTM engineers who build or own the list pipeline.
- Founders who run outbound themselves and want a system that runs without them every day.
- Anyone deciding between "buy one more data tool" and "build a pipeline around several".

## The engine on one page

```mermaid
flowchart LR
    subgraph S[Company sources]
        A1[Apollo company search]
        A2[Licence registers]
        A3[ATS job boards]
        A4[Funding feeds]
        A5[Exa search and lookalikes]
        A6[Event exhibitor lists]
    end
    S --> Q[(One queue of companies with a dated signal)]
    Q --> X1{Exclusions and cooldown}
    X1 -->|pass| FIT{Free fit check}
    FIT -->|fit| PPL[People: Apollo free search, team pages, registers]
    PPL --> WF[Email waterfall: pattern, verify, paid finders]
    WF --> V{Verified and kept?}
    V -->|ok| X2{Email exclusions and dedupe}
    V -->|catch-all on a proven pattern| CA[Catch-all campaign]
    X2 --> SEQ[Sequencer campaign]
    SEQ --> R[Reply handling]
    R --> CRM[(CRM and suppression lists)]
    CRM -.feeds.-> X1
```

Read it left to right. Free reads fill the queue. Cheap checks remove bad rows before anything costs money. Paid
steps run only on named buyers at fit companies that the free steps missed. Replies and unsubscribes flow back into
the exclusion layer, so the next run never repeats a mistake.

## Why a pipeline beats one tool

One database covers part of a market. In one operator's October 2026 test, the same tool gave a verified lead at
12% of companies under payments tags and at 2.5% under crypto tags. Companies found through hiring signals gave a
verified lead 36% of the time. Each source reaches companies the others miss, and each email finder fails on a
different set of people. The engine stacks them in cost order and records which layer produced each row, so you
can see where your coverage comes from and what it costs. `docs/02-why-not-just-apollo-or-findymail.md` shows the
math.

## What to expect

Figures marked "measured" are one operator's measured results, October to December 2026, on B2B companies of 8
to 500 staff. Treat them as a starting point for your own pilot. Your market, titles and countries will move them.

| Measure | Planning range | Basis |
|---|---|---|
| Verified leads per 100 fit companies, free steps only | 10 to 20 | Measured: about 15 per 100 in free mode (Oct 2026) |
| Verified leads per 100 fit companies, with paid finders | 25 to 35 | Estimate from published finder rates on the rows the free path missed |
| Verifier checks per person on the pattern step | 2 to 3 | Measured |
| Cost per verified lead, free steps | $0.01 to $0.03 | Estimate: about 2.5 checks at $0.0039 plus a page read |
| Cost per verified lead, blended with paid finders | $0.05 to $0.15 | Worked example in `docs/10-pricing.md` |
| Share of verifier results that are catch-all | about 20% | Measured: 6,355 results, Oct 2026 |
| Verified addresses that fail again 80 days later | about 7% | Measured: 7.3% of 4,803 |
| Bounce rate after re-verifying within 14 days of send | under 2% | Target held across campaigns |
| Starter running cost | about $150 a month | `docs/10-pricing.md` |

## Map of the docs

| Doc | Read it when you want to |
|---|---|
| [01 Architecture](docs/01-architecture.md) | See the whole pipeline, the waterfall and the daily schedule as diagrams |
| [02 Why not just Apollo or Findymail](docs/02-why-not-just-apollo-or-findymail.md) | Compare one tool with the engine on coverage, cost, catch-alls, signals and lock-in |
| [03 Company sources](docs/03-company-sources.md) | Pick the sources that reach your market and size it honestly |
| [04 People sources](docs/04-people-sources.md) | Name the right buyer, including when a database hides the last name |
| [05 Email waterfall](docs/05-email-waterfall.md) | Find addresses in cost order and stop at the first verified one |
| [06 Verification](docs/06-verification.md) | Verify, handle catch-alls, and re-verify before send |
| [07 Signals](docs/07-signals.md) | Add a dated reason to every email: hiring, funding, licences, events, tech changes, on-chain |
| [08 Exclusions and compliance](docs/08-exclusions-and-compliance.md) | Keep customers, partners and opt-outs out; meet GDPR, PECR and CAN-SPAM |
| [09 API setup](docs/09-api-setup.md) | Get each key, test it with curl, and know the limits |
| [10 Pricing](docs/10-pricing.md) | Build a starter budget and a scale budget, with cost per verified lead |
| [11 Automation and agents](docs/11-automation-and-agents.md) | Run it on cron with caps, kill switches and alerts; let Claude Code agents do the daily work |
| [12 Claude skills](docs/12-claude-skills.md) | Install the skill templates in `skills/` |
| [13 Runbook](docs/13-runbook.md) | Set it up on day one, then run the daily, weekly and monthly routine |

Code: [`reference/`](reference/README.md). Skills: [`skills/`](skills/).

## Quick start

1. Read `docs/13-runbook.md` section 1 and follow the numbered steps.
2. Start with the free layers: registers, ATS boards, funding feeds, Apollo free people search, pattern guesses
   with MillionVerifier. Budget: one MillionVerifier pack.
3. Run a dry run, then 20 live companies, then read the counts per step.
4. Add a paid finder only after the counts show where the free path stops. `skills/data-vendor-pilot` gives the
   test.

## What is in this repo and what is not

In: the method, the decision tables, vendor prices with read dates, reference code with placeholders, cron and
systemd templates, skill templates.

Out: lead lists, people data, reply text, exclusion list contents, keys, server addresses and any client or
employer information. The `.gitignore` blocks `.env`, CSV files, `state/`, `logs/` and `data/`, so a working
install inside this folder does not leak into a commit.

## Prices and vendor figures

Every price in this repo carries its read date, mostly 25 October 2026. Prices change. Check the vendor page
before you buy. Figures a vendor publishes about itself are labelled "vendor reports". Benchmarks published by a
company that sells a competing finder are labelled as such. A price read from a reseller or review site is
labelled "third-party".

## Licence

MIT. See [LICENSE](LICENSE).
