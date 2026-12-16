# 07 Signals

A signal is a dated, checkable fact that gives a company a reason to talk now: it just got a licence, it opened
three SDR seats, it announced a Series A, it is exhibiting at an event next month. The engine uses signals twice:
to choose which companies enter the queue, and to write the first line of the email from the record.

## The rules

1. Every signal row carries `detail`, `date` and `source_url`. If a person cannot check it in one click, it is not
   a signal.
2. Code writes the opening line from the record. A model may judge fit. It writes no facts.
3. Signals expire. The reference default is 45 days. "You just raised" reads badly in month four.
4. Rank by how close the signal is to the buying moment: an event next month, a new licence, hiring for the role
   you replace or support, a fresh round, a technology change, a lookalike match.
5. Measure each signal by interested replies per 1,000 sends, after 200+ sends. Some signals that sound strong
   reply at zero.

## The signal table

| Signal | Source | Cost | What the line says | Code |
|---|---|---|---|---|
| GTM hiring | ATS boards (Greenhouse, Lever, Ashby, Workable, SmartRecruiters and more), Workable search | Free | "...has 4 open go-to-market roles, including two SDR seats" | `sources/ats_boards.py` |
| SDR hiring (3+ SDR seats ranks first) | ATS boards plus Apollo free people search for the current SDR count | Free | "...is hiring three SDRs on top of a team of five" | `ats_boards.signal_for` (`sdr_seats`) |
| Funding | Free RSS (Crunchbase News, TechCrunch fundraising, EU-Startups, tech.eu, UKTN, BetaKit, Google News searches), SEC Form D, Exa latest round | Free; Exa about $0.022 a search | "...announced a $12M Series A on 3 Dec" | `sources/funding_feeds.py` |
| Licence | FCA, EBA, ESMA MiCA, FINTRAC registers | Free | "...was authorised as a UK payment institution on 1 Dec" | `sources/registers.py` |
| Event | Sponsor and exhibitor pages; side-event calendars | Free | "...is exhibiting at <event> on <date>" | yours (doc 03 shows the page shapes) |
| Federal contract won | USAspending new awards | Free | "...won a $1.2M federal contract on 12 Nov" | yours |
| Technology change | Your own homepage scan; BuiltWith; Store Leads | Free for your own list; BuiltWith $295 a month | "...added <tool> to its site this month" | yours (below) |
| On-chain | DefiLlama protocol TVL, day-over-day change | Free | "...TVL grew 40% this month" | yours |
| Champion job change | Your CRM contacts at a new company; officer register resigned dates; Apollo (credits) | Free to credits | "...joined <company> as head of sales in October" | yours |

## Hiring

What works:

- Poll known boards daily. Discover new boards weekly through Workable's cross-company search and VC portfolio
  boards.
- Classify titles with a regex first. Send only ambiguous titles to a small model.
- Count SDR seats. A company opening 3 or more is scaling outbound and has budget for it.
- Record the oldest open posting. A seat open 60+ days has been hard to fill.
- Remove agencies. Sales outsourcing firms post SDR jobs too.

Measured: companies found through GTM hiring gave a verified lead 36% of the time; SDR hiring 17% (one operator,
Oct 2026). Reply quality is a separate question: in the same operator's review, one hiring-signal campaign drew no
interested replies while a segment defined by what the company sells replied 4% to 10%. Measure each signal on
interested replies.

## Funding

- Keep pre-seed to Series B. Later rounds have procurement and incumbents.
- Drop roundups ("biggest rounds this week") and fund closes.
- Resolve the domain with care. A funding headline gives a name, and names collide.
- Exa's company category returns the latest round with its date, so it doubles as a funding filter.
- Crunchbase's round search is on its Enterprise API only (third-party: from about $50K a year). The free feeds
  cover the announcements most teams need.

First run of the free feeds (one operator, 25 Oct 2026): 512 items, 226 funding headlines, 29 companies queued.

## Licences

Registers publish the date a firm was authorised. A new payment institution, e-money institution or crypto-asset
service provider is building banking partners, compliance tooling and sales in the months after authorisation.

- Filter on authorised or registered status and an effective date in the window (14 to 60 days).
- Count active rows only (doc 03 pitfall).
- FCA rows have no website. ESMA and FINTRAC rows usually do.

## Events

- Read sponsor and exhibitor pages weekly, from about 10 weeks before the event.
- A sponsor pays to meet buyers. That budget is the signal.
- Side-event calendars list hosts and up to 10 featured guests per event, picked by the host. They are not
  attendee lists. Featured guests are personal data: keep them out of public pages.

## Technology changes

A tool on a company's homepage is a fact you can read yourself. BuiltWith sells the history ($295 a month). Your
own scan of the companies you already hold costs nothing:

1. Match each vendor's own script host in the page source (for example a chat widget's CDN host). A wrong rule
   misses the tool; it cannot put a false tool name in an email.
2. Keep visible text mentions separate, at low confidence. Never put a mention-only tool in an email.
3. Store first seen and last seen dates per tool per company. Count a tool as removed after 2 scans in a row
   without it.
4. Scan each company again after 7 days. One 1-CPU server with 5 threads scanned about 29 companies a minute.
5. Count the audience before you write copy: run the "who runs tool X" query first.

Measured prevalence is often low. In one scan, 12 of the first 184 homepages (6.5%) ran a visitor identification
tool. A tool angle needs the full scan before anyone judges it.

## On-chain

For crypto infrastructure buyers, DefiLlama's free protocols endpoint gives TVL per protocol. A day-over-day or
month-over-month change past a threshold is a signal. Match protocols to companies by website.

```bash
curl -s https://api.llama.fi/protocols | head -c 600
```

## Champion job changes

A person who bought from you, or replied with interest, and then moved to a new company, often replies first. Sources: your CRM (a contact whose domain changed), officer registers (a new appointment), enrichment
tools that match people at their current employer. Treat the person as a new contact at the new company: run the
exclusions and the cooldown again.

## Writing the line

`lead_engine.opening_line` builds the line from the record:

```python
f"Saw that {company} {detail}."     # "Saw that Example Payments was authorised as a UK payment institution on 1 Dec."
```

Rules for signal copy:

- One fact, with its date. No adjectives about the company.
- Say nothing about their spend, results or quality.
- If the fact may have changed (an ad that stopped, a job that closed), check it on the day of send or write it in
  the past tense with the month.
- Every merge field needs a fill rate. Under 100%: rewrite the sentence so it reads without the field, or split the
  list into two campaigns.
