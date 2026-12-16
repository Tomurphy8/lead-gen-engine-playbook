# 08 Exclusions and compliance

Exclusions run before any paid step and again before upload, on every path. They protect relationships (customers,
partners, investors), your sender reputation (duplicates, role inboxes, people who asked to stop), and your legal
position. This doc lists the layers, the cooldown rules, unsubscribe handling, data retention, and the main rules
of GDPR, UK PECR, CAN-SPAM and CASL as they apply to B2B cold email.

Treat this as an operator's planning summary. Have counsel review your setup for each country you email.

## The exclusion layers

Load every layer through one class (`reference/exclusions.py`), so one edit reaches every source, script and
agent. Never copy a list into a script.

| Layer | What it holds | Where it comes from | Check |
|---|---|---|---|
| Do-not-contact companies and domains | Anyone who asked to be left alone, plus your own list | Replies, your team | `Exclusions.domain`, `Exclusions.company` |
| Do-not-contact people and unsubscribed addresses | Every "remove me", every hard bounce, every complaint | Reply handling, sequencer exports | `Exclusions.person`, `Exclusions.email` |
| Customers and open opportunities | Accounts in an active deal or contract | Daily CRM export | domain file |
| Partners and investors | Your channel partners, integration partners, your own investors and their portfolio where agreed | Leadership | company and domain files |
| Competitors | Companies that sell what you sell | Your list plus a name rule | `competitors_file` |
| Agencies and services firms | Marketing, staffing and outsourcing firms that pass size filters | Name, industry and description rules | `Exclusions.company` |
| Investors and funds | Names with capital, ventures, fund, holdings | Name rule plus a homepage read | `Exclusions.company` |
| Already in a campaign | Every domain in every sequencer campaign | Rebuild from the sequencer API before each upload | `sequencer_domains_file` |
| Sequencer global block list | Domains and addresses blocked at the account level | The sequencer | Keep `ignore_global_block_list: false` on upload |
| Cooldown per company | Companies emailed in the last N days | `state/contacted_domains.json` | `Exclusions.domain` |
| Titles out of scope | Investor, board, advisor, intern, assistant, recruiter, talent, former, chief of staff | Title rule | `Exclusions.person` |
| Mailbox types | Role inboxes (info@, support@, careers@), free mailbox domains | Rule | `Exclusions.email` |
| Held sources | Any list without confirmed rights to use it for outreach | Your source register | Keep them out of the engine |

### Rules that make the layers work

- Rebuild the "already in a campaign" set from the sequencer before each upload. A local copy goes stale: in one
  operator's December 2026 run, the live check found 18 more campaign domains than the local file held.
- Dedupe by domain inside a run and across runs. A second run of the same import doubles every row unless the
  script checks first.
- Count exclusion hits by layer in every run. A layer that never hits is either empty or broken.
- Keep the files out of git (`.gitignore` blocks `data/`).

## Cooldowns

| Situation | Rule |
|---|---|
| A company was emailed | Nobody new at that company for 90 days (`cooldown_days`) |
| The company's last thread ended with no reply or a plain "no" | Some teams shorten this to 30 days for a new person and a new angle. Choose one rule and write it down |
| An open conversation with anyone at the company | Nobody else at that company is emailed until it closes, then 90 days |
| "Not now" or "ask me next quarter" | Requeue the same person after the date they gave, or 60 to 90 days |
| "Wrong person" | Ask who owns it; add the named person with a note of the referral |
| The engine checked a company and found no lead | Check it again after 90 days at most once (`seen.json`) |

## Unsubscribe handling

1. Every email names the sender and gives a plain opt-out line, for example: `Reply "no" and we won't follow up.`
2. Classify every reply. The classes: interested, not now, wrong person, objection, out of office, remove me,
   bounce.
3. "Remove me", "unsubscribe", "stop", a complaint, or any wording that objects to the contact: add the address to
   the unsubscribed file, the sequencer's global block list and the CRM do-not-contact flag, the same business day.
   It applies on every channel (email, phone, LinkedIn).
4. A plain "no" or "not interested": stop the sequence for that person. Treat any repeat contact as a new offer
   after the cooldown, and never for a person who objected.
5. A hard bounce: add the address to the unsubscribed file. Check the domain's other rows.
6. Keep the suppression list for as long as you do outreach. You need it to honour the opt-out. Store the minimum:
   the address (or its hash) and the date.

## GDPR (EU and UK GDPR)

Named people at companies are personal data, even at work addresses and even when the data came from a public
register.

| Requirement | What to do |
|---|---|
| Lawful basis | Legitimate interests (Article 6(1)(f)). Write a legitimate interests assessment: the purpose, why outreach to this role is necessary for it, and the balancing test (a role-relevant B2B offer, an easy opt-out, minimal data) |
| Data minimisation | Store name, title, company, work email, source and signal. No personal phone numbers, no personal social profiles, no home addresses |
| Transparency (Article 14) | Data not collected from the person: tell them where it came from at the first communication. Name the source in the email ("I found you on the FCA register"). Give your privacy notice address in the signature or on request. Ask counsel how this fits a plain-text first email with no links |
| Right to object (Article 21) | An objection to direct marketing is absolute. Stop at once and suppress |
| Access requests (Article 15) | Answer within one month. Know where a person's data lives: `out/`, `state/`, the sequencer, the CRM. Search by address and by domain |
| Retention | Write a period (for example 12 months for prospects who never replied) and run a monthly delete job. Keep the suppression list |
| Registers as a source | Register names are personal data. Email executive officers only, never nominee or non-executive directors |
| Country rules | Some EU countries require prior consent for B2B marketing email (Germany is the common example). Hold leads in those countries for review |

## UK PECR

- Email to corporate subscribers (limited companies, LLPs, PLCs, public bodies) does not need prior consent. The
  sender must be identified and the email must give a valid way to opt out.
- Sole traders and some partnerships are individual subscribers. Marketing email to them needs consent, unless the
  soft opt-in applies (it rarely applies to cold outreach). Call or use LinkedIn for those firms instead. Check the
  company type in Companies House before you email.
- UK GDPR still applies to the named person at a corporate subscriber.
- Phone: screen every number against TPS and CTPS, and against your own do-not-call list, on the day of the call.

## CAN-SPAM (United States)

Applies to every commercial email, B2B included.

- No false or misleading header information (From, Reply-To, routing).
- No deceptive subject lines.
- Identify the message as a solicitation in a clear way.
- Include a valid physical postal address.
- Give a clear way to opt out; it must work for at least 30 days after the send.
- Honour opt-outs within 10 business days. Do not charge for or complicate the opt-out.
- You are responsible for what an agency or tool sends for you.

## CASL (Canada)

- Commercial electronic messages need consent. Implied consent can exist when the person published the address
  conspicuously, did not state that they refuse unsolicited messages, and the message relates to their role.
- Identify the sender, give contact details and an unsubscribe mechanism; process unsubscribes within 10 business
  days.
- Keep a record of why you believe implied consent applies for each source.

Australia (Spam Act) and other markets have their own consent rules. Check before you add a country.

## Source rights

Keep a short register of every source: name, how you got it, the terms, the lawful basis, the date. Before a new
source enters the engine, answer three questions:

1. Do the terms of the site or tool allow this use? (LinkedIn, GitHub, G2, Wellfound and Google Maps scraping fail
   here.)
2. Did the people in the list expect to be contacted for this? (An event guest list shared with you does not pass.)
3. Can you name the source in the email without embarrassment?

## Data handling in the engine

- `.env` is mode 600 and never committed. Keys appear in no log, alert or error message (`common.redact`).
- `out/` and `state/` files are mode 600 in mode 700 folders.
- The verify ledger stores a hash of each address.
- Alerts carry counts, never names or addresses.
- Lead files never go into git, chat tools or shared drives without access control.
