# 02 Why not just Apollo or Findymail

You get the cost and coverage of one tool against the engine, at 1,000 and 5,000 named buyers a month. The engine
uses Apollo and Findymail too, each as one layer of the waterfall.

In this doc:
- [Why use several sources](#why-use-several-sources)
- [The comparison](#the-comparison)
- [The cost math](#the-cost-math)
- [Where Apollo sits inside the engine](#where-apollo-sits-inside-the-engine)
- [Where Findymail sits inside the engine](#where-findymail-sits-inside-the-engine)
- [When one tool is enough](#when-one-tool-is-enough)

## Why use several sources

One database covers part of a market. In one operator's October 2026 test, the same tool gave a verified lead at
12% of companies under payments tags. Under crypto tags, it gave one at 2.5%. Companies found through hiring signals gave a
verified lead 36% of the time.

Each source reaches companies that the others miss. Each email finder fails on a different set of people. The
engine runs them in cost order and records which layer produced each row. The record shows where your coverage
comes from and what it costs.

Most teams start with one tool. Apollo gives you a company database, a people database and email reveals in one
login. Findymail had the highest coverage in most published tests for a known name and domain.

All prices were read on 25 October 2026 unless a line gives another date. Check the vendor page before you buy.

## The comparison

| Dimension | Apollo alone | Findymail alone | This engine |
|---|---|---|---|
| Where it starts | A segment: tags, size, country | A known full name and a domain | A segment, a written ICP, a seed customer, a register, a job board or a feed |
| Company coverage | One database. In one operator's test, 12% of companies under payments tags and 2.5% under crypto tags gave a verified lead (Oct 2026) | None. You bring the company list | Every layer in doc 03. Hiring-signal companies gave a verified lead 36% of the time in the same test |
| People | Names, titles, seniority. Free search masks last names ("Gi***t") | None. You bring full names | Apollo free search, team pages, officer registers, paid people search for gaps |
| Email coverage (published tests) | 68.1% coverage, 91.3% accuracy, 6.5% false positives (Anymail Finder test, 23 Jun 2026, 5,000 contacts; Anymail Finder sells a competing finder). 71.5% live-verified (OrbiSearch, 8 Aug 2026, 288 contacts) | 70.9% coverage, 95.6% accuracy (same Anymail Finder test). Highest coverage in most published tests | Free steps first (one operator measured about 27% of named buyers verified on pattern guesses alone), then paid finders on the rest. Coverage depends on how many full names you hold (worked example below) |
| Cost per verified email | 1 to 2 credits per buyer: $0.026 to $0.052 inside a Basic plan, $0.20 to $0.40 on top-up credits | Charged only on found: about $0.02 at full use of $99 for 5,000; $0.049 on Basic $49 for 1,000 (vendor page, 17 Nov 2026) | Free steps about $0.01 to $0.03 per verified lead; paid steps only on the rows they missed |
| Catch-all handling | Returns an email status. Verify every email address yourself | Vendor reports its own catch-all check and refunds credits when bounces pass 5% (vendor guarantee) | MillionVerifier flags catch-all (about 20% of results, measured). Keep only on a proven pattern or with a second check; send in a separate campaign |
| Signals | Job postings and funding data, both on credits | None | Hiring (ATS boards), funding (RSS, Form D, Exa), licences (registers), events, tech changes, on-chain, all with a date and a source URL |
| Freshness | Database refresh cycle; each person row shows `last_refreshed_at` | Real-time lookup and check at the time of the call (vendor reports) | Registers and boards read daily. Every email address re-verified within 14 days of send |
| Lock-in | Monthly credits; top-ups at $0.20 a credit (third-party summaries) | Credits roll over up to 2x the plan (vendor page, 17 Nov 2026) | Each vendor sits behind one connector and one config line. Change the order or drop a vendor with one config edit |
| Failure mode | Credits run out mid-month: searches and reveals answer HTTP 422 | Rows without a full last name cannot run | A paid step that never runs because its inputs are missing (doc 05 pitfall). The counts per step show it |

## The cost math

Replace these assumptions with your own pilot numbers:

- You need verified email addresses for N named buyers a month at companies that passed a fit check.
- Apollo spends 1 credit per reveal, plus up to 1 credit per company enrich or search. One operator's account
  spent about 2 credits per lead found (Oct 2026). The table shows both ends.
- Apollo Basic: $65 a month for 2,500 credits (monthly billing; $49 a month on annual). Top-up credits: $0.20 each
  (third-party summaries, Oct 2026). Larger Apollo plans lower the credit price; this doc did not read them.
- Coverage from the published Anymail Finder test (run by a competing vendor): Apollo 68.1%, Findymail 70.9%. After
  your own verifier: assume 90% of Apollo finds and 95% of Findymail finds pass as "ok".
- Engine: pattern guesses verify about 30% of buyers at about 2.5 MillionVerifier checks each ($0.0039 a check).
  Icypeas then finds 40% of the rest (published find rates run 31.6% to 60.4%; the rows left are harder), 85% pass
  re-verification. Findymail runs only on rows with a full last name (assume half of what remains) and finds 30%
  of those. Team page reads cost about $0.001 a company.
- Findymail alone needs full names. The table adds Sales Navigator Core ($119.99 a month) as the name source, and
  shows the cost without it for teams that already hold names.

### 1,000 named buyers a month

| Option | Monthly cost | Verified email addresses | Cost per verified |
|---|---|---|---|
| Apollo alone, 1 credit per buyer | $65 (1,000 of 2,500 credits) + $2.65 verification = $67.65 | 612 | $0.11 |
| Apollo alone, 2 credits per buyer | $65 (2,000 of 2,500 credits) + $2.65 = $67.65 | 612 | $0.11 |
| Findymail alone, names from Sales Navigator | $49 Basic + $119.99 + $2.77 = $171.76 | 674 | $0.25 |
| Findymail alone, names already held | $49 + $2.77 = $51.77 | 674 | $0.077 |
| Engine, free steps + Icypeas Basic | $0.67 pages + $9.75 checks + $19 Icypeas + $1.09 re-checks = $30.51 | 538 | $0.057 |
| Engine, free steps + Icypeas + Findymail Basic | $30.51 + $49 + $0.27 = $79.78 | 604 | $0.13 |

At this volume, plan floors set most of the cost. Apollo Basic is a fair deal if one database covers your market.
At 1,000 a month, the engine gains most on company coverage and catch-all control. Add Findymail when the rows with
full names justify its plan floor.

### 5,000 named buyers a month

| Option | Monthly cost | Verified email addresses | Cost per verified |
|---|---|---|---|
| Apollo alone, 1 credit per buyer | $65 + 2,500 top-up credits ($500) + $13.26 = $578.26 | 3,060 | $0.19 |
| Apollo alone, 2 credits per buyer | $65 + 7,500 top-up credits ($1,500) + $13.26 = $1,578.26 | 3,060 | $0.52 |
| Findymail alone, names from Sales Navigator | $99 Starter (5,000 credits) + $119.99 + $13.83 = $232.82 | 3,368 | $0.069 |
| Findymail alone, names already held | $99 + $13.83 = $112.83 | 3,368 | $0.034 |
| Engine, free steps + Icypeas Premium + Findymail Basic | $3.33 + $48.75 + $39 + $5.46 + $49 + $1.35 = $146.89 | 3,020 | $0.049 |

Notes on the 5,000 table:

- Apollo on top-up credits gets expensive fast. A larger plan narrows the gap. Price it before you commit.
- Findymail alone is the cheapest per verified email address when you already hold full names and a company list.
  Most teams hold a segment. Getting 5,000 full names a month from Sales Navigator means many capped exports, and
  LinkedIn's terms ban scraping (doc 04).
- The engine's coverage depends on full names. With a full last name on every row, the engine runs Findymail on
  every row the cheap steps miss. Its coverage is then at least Findymail's. The cheap steps take about 30% of rows
  for about $0.01 each.

### What the table leaves out

- Company sourcing. Apollo alone and Findymail alone need a list. The engine's registers, boards and feeds are free
  and dated. Exa company search costs about $0.022 for 25 companies.
- Signals. The engine puts a dated reason in each first line. The table does not price its effect on replies.
  Doc 07.
- Bounces. A list with 6.5% false positives (the Apollo figure in one competitor-run test) costs sender reputation.
  The engine re-verifies every email address within 14 days of send, with a bounce target under 2%.
- Your time. Apollo alone is one login. You run the engine as a pipeline. Agents can do its daily work (doc 11).

## Where Apollo sits inside the engine

| Use | Endpoint | Cost |
|---|---|---|
| Company search by tag, size and country | `POST /api/v1/mixed_companies/search` | Credits (answers 422 when out) |
| Free people search: first name, title, masked last name, `has_email`, `total_entries` | `POST /api/v1/mixed_people/api_search` | Free: it answered with 0 credits in Oct 2026 |
| Market sizing by tag | Same free people search, counting companies | Free, but the count is an upper bound (doc 03 pitfall) |
| Sales team size (how many SDRs a company employs) | Same free people search with SDR titles | Free |
| Email reveal for a full name | `POST /api/v1/people/match` | 1 credit; the last paid waterfall step |

## Where Findymail sits inside the engine

| Use | Endpoint | Cost |
|---|---|---|
| Email for a full name and a domain | `POST https://app.findymail.com/api/search/name` | 1 finder credit on found; free on a miss |
| Email from a LinkedIn profile URL when the name is missing | `POST https://app.findymail.com/api/search/business-profile` | 1 credit on found |

Findymail runs late in the waterfall because it needs a full name and has a $49 plan floor. When most of your rows
carry full names (a Sales Navigator export, an officer register, a team page), move it earlier.

## When one tool is enough

- Your market is one tidy Apollo segment, your volume is under about 2,000 buyers a month, and bounces stay under 2%
  after your own verification. Use Apollo Basic and a verifier.
- You hold a clean list of full names and company domains. Use Findymail and a verifier.

Build the engine in these cases:
- The campaign runs dry.
- The database misses the companies your best customers look like.
- Masked names block your finders.
- You need a dated reason to write to each company.
