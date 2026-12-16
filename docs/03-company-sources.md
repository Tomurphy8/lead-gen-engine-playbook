# 03 Company sources

You get a company list that reaches your whole market, with the cost of each part. Each company source layer adds
companies that the other layers miss, at a known price and with a run command.

In this doc:

- [The coverage rule](#the-coverage-rule)
- [The layers](#the-layers)
- [Procedure: build a list from every layer](#procedure-build-a-list-from-every-layer)
- [Pitfalls](#pitfalls)

## The coverage rule

1. Write the cell in one line before you start: segment, persona, countries, size band, offer, target campaign.
2. Give every layer below a row count for that cell, or the line "not applicable: <reason>".
3. Run the free layers in full first. Spend money only on a gap that the coverage check measured.
4. Keep one industry and one persona per list. A campaign that mixes them cannot use same-industry proof.

### Size band and buyers per company

The reference config uses 8 to 500 staff. Above 500, buying committees and procurement change how deals close. Below
8, most companies cannot pay for a B2B service. Inside the band, email these buyers:

| Staff | Who to email | Why |
|---|---|---|
| 8 to 50 | Up to 2 founders or CEOs | The founder owns revenue |
| 51 to 250 | 1 founder plus 1 sales leader | Both feel the pipeline problem |
| 251 to 500 | Up to 2 sales leaders (a founder only when no sales leader is known) | The sales leader owns the number |

Treat 251 to 500 as its own segment with its own copy. Set the bands in `config.json` (`people.bands`).

## The layers

Prices were read on 25 October 2026 unless a line gives another date. "Vendor reports" marks a vendor's own figure.
"Third-party" marks a price read from a reseller or review site.

### Database search

| Source | What it reaches | Volume or yield | Cost | How to run |
|---|---|---|---|---|
| Apollo company search | A large tagged B2B base: industry tag, size, country | One operator, Oct 2026: 394 of 3,382 companies under payments tags gave a verified lead (12%); 69 of 2,737 under crypto tags (2.5%) | 1 credit per enrich; HTTP 422 when credits run out | `POST /api/v1/mixed_companies/search` with `q_organization_keyword_tags` and `organization_num_employees_ranges`. Doc 09 |
| AI Ark | Company and people search, 400M+ people (vendor reports) | No published test found | Free 100 credits a month; $49 a month for 5,000 | API with `X-TOKEN` header. Use it as a people search (doc 04) |
| Crunchbase | Funded companies, rounds, investors | | News RSS free. Basic API closed to new keys (vendor docs, 22 Oct 2026). Pro (third-party: $49 a month annual, $99 monthly) and Business ($199 a month annual) have no API. Round search is on the Enterprise API only (third-party: from about $50K a year) | Use the free Crunchbase News feed in the funding layer instead |

### Search and lookalikes

| Source | What it reaches | Volume or yield | Cost | How to run |
|---|---|---|---|---|
| Exa search API | Companies that match a written description; lookalikes when you name a seed company; job posts on ATS hosts | One pilot, Dec 2026: 9 searches for $0.198 queued 25 new companies; 62 were already in campaigns and 62 were outside the staff band | $7 per 1,000 requests (up to 10 results) plus $1 per 1,000 extra results: about $0.022 for 25 companies. Free tier $10 a month plus a one-time $10 bonus. 10 requests a second | `reference/sources/exa_source.py`. `category: "company"` returns name, description, staff, HQ country and latest round |
| Exa Websets | Lists checked against written criteria, with optional email or phone enrichment | Not tested | Third-party (15 Oct 2026): Starter $49 a month for 8,000 credits (10 a verified row: about $0.06 a row); Pro $449 a month. Free plan caps a Webset at 25 results (vendor). Billed apart from search credits | Use when every row must pass written criteria |
| DiscoLike | Lookalikes from up to 10 seed domains; company profiles by domain | One pilot, Dec 2026: 5 positive-reply seeds and 50 records gave 22 new queued companies (44% usable); 30 profile lookups gave 8 usable (27%) | Starter $99 a month for 28,000 records; pay as you go $5 per 1,000 new records (docs read 14 Dec 2026). A repeat record is free inside the billing window | `GET https://api.discolike.com/v1/discover?domain=a.com&domain=b.com&max_records=50`. The API rejects unknown parameter names |
| Ocean.io | Lookalikes from seed domains | Not tested | Third-party: about $0.071 a credit from 750 credits (about $53 a month); 0.2 credits a result | `POST https://api.ocean.io/v3/search/companies` with `lookalikeDomains` |

Use the companies that replied with interest as lookalike seeds. They show who wants what you sell this quarter.

### Public registers

| Source | What it reaches | Volume | How to run |
|---|---|---|---|
| UK FCA register | Payment institutions (PSD) and e-money institutions (EMI), with status and effective date | Total rows: PSD 3,129 and EMI 474 (12 Oct 2026). Active on 15 Dec 2026: 881 PSD and 293 e-money firms | Daily CSV downloads, no key. `reference/sources/registers.py`. No website column: resolve the domain |
| EU EBA PSD2 register (EUCLID) | Payment and e-money institutions across the EU | 1,039 PI and 432 EMI rows (12 Oct 2026). Active on 15 Dec 2026: 802 PI and 359 EMI | Metadata endpoint names a daily 20 MB zip with a 220 MB JSON file. In `ENT_AUT`, an even number of dates means the licence was withdrawn |
| ESMA MiCA interim register | Crypto-asset service providers, all with a website | 370 CASPs (12 Oct 2026); 427 on 15 Dec 2026 | `CASPS.csv`, dates dd/mm/yyyy. Also `EMTWP.csv` for e-money token issuers |
| Canada FINTRAC MSB register | Money services businesses, with website and services offered | 8,811 rows; 491 approved in the 60 days to 12 Oct 2026 | `reg-eng.csv`, cp1252, multiline header cells |
| Officer registers | Full names with role | SEC Form D: about 5,500 filings a month. UK Companies House officers (the resigned date catches leavers). France recherche-entreprises and Norway Brreg return directors with role, no key | Companies House needs a free key: 600 calls per 5 minutes. Doc 04 |
| SEC Form D | US private raises filed in the last 14 days, with executive officers | One dry run, 30 Nov 2026: 1,306 filings, 91 at $250K or more | Free with a declared User-Agent, under 10 requests a second. Drop pooled funds by industry group |
| USAspending | Small businesses that won a federal contract in the last 30 days, with amount and agency | One dry run, 30 Nov 2026: 182 awards, 141 recipients, 27 websites found | Free, no key. Matching the legal name to a website is weak; SAM.gov entity data (free key) fixes it |
| Trade registers | Licensed trades by region (for local-business markets) | Varies | Free in most countries |

A new licence is a signal. A newly licensed firm must build its go-to-market next. Doc 07 gives the email line for
this signal.

### Hiring

| Source | What it reaches | Volume or yield | Cost | How to run |
|---|---|---|---|---|
| ATS job boards | Companies with open GTM, sales or SDR seats | One operator, Oct 2026: 201 of 563 GTM-hiring companies (36%) and 39 of 236 SDR-hiring companies (17%) gave a verified lead. Workable search alone returned 2,074 AE jobs (12 Oct 2026) | Free | `reference/sources/ats_boards.py`: Greenhouse, Lever, Ashby, Workable, SmartRecruiters. The source system also polled Teamtailor, Recruitee, Personio, Workday, Pinpoint, BambooHR, HiBob, Rippling, Gem, Breezy and six remote job APIs |
| VC portfolio job boards | Startups in a fund's portfolio with open GTM roles, often with staff band and sector | One run, 9 Dec 2026: 342 companies in 32 portfolios, 164 eligible after exclusions | Free (Getro and Consider boards expose JSON with no key) | Read the GTM function filters only. Check each row by hand: board tags are loose |

### Events

| Source | What it reaches | Volume | How to run |
|---|---|---|---|
| Sponsor and exhibitor pages | Companies that pay to meet buyers in the coming weeks | Read Oct 2026: Money20/20 USA 454, Europe 428, Asia 45; Sibos 272 (public JSON API); Token2049 Singapore 340, Dubai 99; Singapore FinTech Festival 297; Fintech Meetup 40; FinovateEurope 91 | Weekly. Many sites embed a `__NEXT_DATA__` JSON block; others need image alt text. Some sit behind bot protection: skip those |
| Side-event calendars | Hosts and featured guests of side events | Up to 10 featured guests per event (host-picked, never the full attendee list) | Luma exposes public calendar and event JSON with no key. Treat guest data as personal data (doc 08) |

### Technology and local

| Source | What it reaches | Cost | Notes |
|---|---|---|---|
| BuiltWith | Companies by the technology on their site | Basic $295 a month; single-site lookups free | A homepage scan of companies you already hold gives the same fact for your own list at no cost (doc 07) |
| Store Leads | Ecommerce stores by platform, apps and size | Premium $75 a month (no export); Pro $250 a month (CSV and API) | For merchant-facing products |
| Google Places API (New) | Local businesses with website and phone | Text Search Pro $32 per 1,000 (5,000 free a month); Details Essentials $5 per 1,000 (10,000 free) (25 Oct 2026). A 12 Dec 2026 read put the website field on the Enterprise SKU: $35 per 1,000 with 1,000 free. Check the SKU table | Use the API. Do not scrape Google Maps |

### What you already hold

| Source | What it reaches | Notes |
|---|---|---|
| Past campaign lists and old exports | People you already found | They decay. One operator held 55,512 people from old lists, 62% pulled in 2023. Old bulk lists bounced 3.7% to 5.2%. Run exclusions, a fresh fit check and fresh verification before reuse |
| Your CRM | Closed-lost deals, churned customers, past champions | A champion who changed jobs is a warm signal (doc 07). Customers and open deals are exclusions (doc 08) |
| Positive replies | Seeds for lookalikes | Feed them to Exa and DiscoLike |

### Sources to skip

| Source | Why |
|---|---|
| LinkedIn scrapers and LinkedIn job scraping | Against LinkedIn's terms. The ATS boards give the same hiring signal |
| GitHub organisation members | GitHub's Acceptable Use Policy bans using that data for unsolicited email |
| Product Hunt API | Commercial use needs permission |
| G2 and Capterra reviewer scraping | Against those sites' terms |
| BuiltIn and Wellfound scraping | Terms ban scraping; Wellfound uses bot protection. Read by hand if you must |
| Google Maps scraping | Use the Places API |
| Any list without confirmed rights | Event guest lists, shared spreadsheets, exports from another company's tool |

## Procedure: build a list from every layer

1. Write the cell line at the top of the build folder's README.
2. Check balances and keys before you plan. Read the real balances from the vendor APIs (doc 09).
3. Run every company layer, free layers first. Save each layer as `raw/<layer>.csv` with `company`, `domain` and
   `source` columns. For a skipped layer, write "not applicable: <reason>".
4. Merge and dedupe by domain. Keep every source per domain in an `n_sources` column. The overlap shows layer
   quality.
5. Run exclusions before any paid call (doc 08).
6. Run the free fit check (a homepage read) before you spend any credits.
7. Name buyers with the size-band rule (doc 04).
8. Find email addresses with the waterfall (doc 05). Write the method in `email_source` on every row.
9. Verify each email address within 14 days of upload (doc 06).
10. Run `reference/coverage_check.py` with every layer you ran. Paste its output in the README.
11. Name the biggest gap and the layer that closes it.
12. If that layer costs money, write an itemised cost table: one-time, monthly, renewal, first invoice.
13. Get the budget owner's yes before anyone buys.

```bash
python3 reference/coverage_check.py \
  --in raw/apollo.csv:apollo --in raw/registers.csv:registers --in raw/ats.csv:ats --in raw/events.csv:events \
  --tam data/market.csv --exclude data/exclude_domains.txt --expect apollo,registers,ats,events
```

Expected: one line per source with rows and unique domains (found by that source only), and an overlap table. The
output also gives the exclusion hit count and the gap to your market file. Exit code 0 means success. Exit code 1
means an expected layer has no file.

## Pitfalls

- Register files keep closed firms. Count active statuses only. On 15 Dec 2026, 1,174 of 3,612 FCA rows were active;
  the rest had statuses such as "Cancelled" and "Revoked".
- Database tag counts overstate a market. In one run on 26 Nov 2026, a sector tag counted 7,539 people at 2,415
  firms. The engine confirmed a domain for 47% of firms. 47% of the sites read did not sell the tagged service. The
  free email path found an email address at 1 firm in 3. Result: 149 verified leads. Quote tag counts as an upper
  bound, and plan on about 6% of tagged firms becoming a lead.
- Namesakes. A domain lookup can return another company with a similar name. A third-party database once mapped a
  company to the wrong domain. A broad tag such as "tokenization" returned card-tokenization firms. Read the
  homepage before you spend on a domain.
- Agencies pass size filters. Sales outsourcing firms post SDR jobs. Run the agency and competitor filter on every
  path.
- Board industry tags are loose. One VC board listed a fund and a job-board network as companies. It also listed a
  closed company, a company outside the sector and a company owned by a large payments group. Check each row.
- The same company appears under two names (a product name and a legal name). Dedupe by domain, then by
  normalised name.
- Some feeds and pages answer 403 to data-centre IP ranges. Test each source from the server that runs the cron.
- Search engines answer scripts with a block page. Do not build a source on scraped search results.
