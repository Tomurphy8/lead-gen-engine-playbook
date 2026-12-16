# Lead Gen Engine Playbook

You get a steady list of the right buyers, with verified email addresses, at companies that have a reason to buy now.

The engine finds each company, buyer and email address, removes people you must not contact and loads the rest into
your sending tool.

## How it works

1. Find companies with a reason to buy now: a new licence, a job post, a funding round or an event.
2. Remove companies that do not fit your market, and the ones you must not contact, such as customers and partners.
3. Find the right person at each company.
4. Find the email address and verify it. Free methods run first. Paid email finders run only when free methods fail.
5. Load each lead into your sending tool, with the reason to buy in the first line of the email.
6. Send replies and opt-outs back to the do-not-contact lists, so the next run skips those people.

```mermaid
flowchart LR
    subgraph S[Where companies come from]
        A1[Company database]
        A2[Licence registers]
        A3[Job posts]
        A4[Funding news]
        A5[Web search and lookalikes]
        A6[Event lists]
    end
    S --> Q[(One list of companies, each with a dated reason)]
    Q --> X1{Do not contact?}
    X1 -->|clear| FIT{Fits your market?}
    FIT -->|yes| PPL[Find the right person]
    PPL --> WF[Find the email address]
    WF --> V{Verified?}
    V -->|yes| X2{Opted out or duplicate?}
    V -->|catch-all domain, known pattern| CA[Catch-all campaign]
    X2 --> SEQ[Main campaign]
    SEQ --> R[Replies]
    R --> CRM[(CRM and do-not-contact lists)]
    CRM -.feeds.-> X1
```

## What it costs

- Starter: about $150 a month for about 600 verified leads from 6 inboxes.
- Scale: about $530 a month for about 3,000 verified leads.
- Cost per verified lead, all costs included: $0.26 at starter and $0.18 at scale.

## Where to start

| If you want to... | Read |
|---|---|
| Decide between one data tool and this engine | [02 Why not just Apollo or Findymail](docs/02-why-not-just-apollo-or-findymail.md) |
| See the whole engine as diagrams | [01 Architecture](docs/01-architecture.md) |
| Find more companies in your market | [03 Company sources](docs/03-company-sources.md) |
| Name the right buyer at each company | [04 People sources](docs/04-people-sources.md) |
| Find email addresses at the lowest cost | [05 Email waterfall](docs/05-email-waterfall.md) |
| Keep bounces low | [06 Verification](docs/06-verification.md) |
| Give every email a dated reason to buy | [07 Signals](docs/07-signals.md) |
| Keep customers and opt-outs out, and meet GDPR, PECR and CAN-SPAM | [08 Exclusions and compliance](docs/08-exclusions-and-compliance.md) |
| Get and test each API key | [09 API setup](docs/09-api-setup.md) |
| See expected results and plan a budget | [10 Pricing](docs/10-pricing.md) |
| Run it every day with caps and alerts, or let agents do the daily work | [11 Automation and agents](docs/11-automation-and-agents.md) |
| Install the Claude Code skills | [12 Claude skills](docs/12-claude-skills.md) |
| Set it up on day one, then run the daily routine | [13 Runbook](docs/13-runbook.md) |
| Read or copy the code | [`reference/`](reference/README.md) |
| Copy the skill templates | [`skills/`](skills/) |

## Where the method comes from

One operator ran this engine on a small Linux server from October to December 2026, for B2B outbound into payments,
fintech and software companies. Prices carry their read date, mostly 25 October 2026.

## What is in this repo

The repo holds the method, vendor prices, reference code with placeholders, cron and systemd templates and skill templates. It holds
no lead lists, people data, reply text, exclusion lists, keys, server addresses, or client or employer information.
The `.gitignore` blocks `.env`, CSV files, `state/`, `logs/` and `data/`, so git ignores the data of a working
install inside this folder.

## Licence

MIT. See [LICENSE](LICENSE).
