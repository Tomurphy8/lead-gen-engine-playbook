---
name: ats-hiring-signals
description: Turn public job boards (Greenhouse, Lever, Ashby, Workable, SmartRecruiters) into dated hiring signals for outbound (companies hiring the role your offer replaces or supports, how many seats, how long the posting has been open), then route each signal to the hiring leader. Use for "who is hiring SDRs", "hiring signal", "job board leads", "companies hiring sales", "ATS scan", or when a segment needs a timely reason to email.
---

# ATS Hiring Signals

A company that hires for the job your product helps with usually has a budget line and a deadline for it. Public
ATS boards publish those jobs as JSON with no key. This skill finds the boards, scans them daily, scores each signal and hands it to
the engine queue. Code: `reference/sources/ats_boards.py`. Doc: `docs/07-signals.md`.

## When to Use
- Your offer replaces, supports or speeds up a role (sales development, account executives, compliance, finance
  ops, engineering).
- A segment needs a dated reason to write ("you have 3 SDR roles open since September").
- Building a list of growing companies in a category.

## Quick Reference
| ATS | Endpoint (no key) | List shape |
|---|---|---|
| Greenhouse | `https://boards-api.greenhouse.io/v1/boards/<slug>/jobs` | `jobs[]` with `title`, `updated_at`, `location.name` |
| Lever | `https://api.lever.co/v0/postings/<slug>?mode=json` | top-level array with `text`, `createdAt` (ms) |
| Ashby | `https://api.ashbyhq.com/posting-api/job-board/<slug>` | `jobs[]` with `title`, `publishedAt` |
| Workable | `https://apply.workable.com/api/v1/widget/accounts/<slug>` | `jobs[]` |
| SmartRecruiters | `https://api.smartrecruiters.com/v1/companies/<slug>/postings` | `content[]` |

| Signal field | Meaning |
|---|---|
| `kind` | `hiring` |
| `detail` | "3 open SDR roles, oldest 47 days" |
| `date` | Oldest matching posting date |
| `source_url` | The public job page |
| `expires` | Signal date + 45 days |

Scoring used in one operator's runs: open seats (more is stronger), oldest posting age (30+ days means the role is
hard to fill), a leader role in the same team (a new head often buys tools), and fit of the company.

Measured in one operator's runs (Oct to Dec 2026): 36% of companies with a GTM hiring signal and 17% with an SDR
hiring signal produced a verified lead. Interested replies from one hiring-signal campaign: 0 in its first sends.
Judge your own signals by interested replies per 1,000 sends. Lead yield alone does not show reply quality.

## Procedure
1. Write the role pattern: the job titles your offer touches (for example `sales development|SDR|BDR|business
   development representative`) and the titles to exclude (`intern|graduate|partner|channel` as needed).
2. Find board slugs: from the careers page URL of each company in your target list; from VC portfolio job boards;
   from a Workable search on the role. Store `company, domain, ats, slug` in `data/ats_boards.csv`.
3. Dry run: `python3 -m sources.ats_boards --boards data/ats_boards.csv --dry-run` (from the engine folder). Expect a count of boards
   read, jobs seen, matching jobs and signals.
4. Live run once a day. Enqueue each signal through `sources.enqueue` (it dedupes and sets the expiry).
5. People: route the signal to the hiring leader (head of sales for SDR roles). The title rule drops recruiter
   and talent titles.
6. Copy: name the role and the count in one line. Never claim to know the reason for the hire.
7. Review the signal's results in the weekly targeting review: interested replies per 1,000 sends.

## Pitfalls
- A wrong slug can return HTTP 200 with zero jobs (SmartRecruiters). Probe with a company you know is hiring.
- Lever dates are epoch milliseconds; Greenhouse `updated_at` changes on edits. Use the earliest date you have.
- Evergreen postings stay open for years. Cap the age you score (for example 180 days).
- Staffing and recruiting agencies post the roles of others. Run the agency filter.
- Boards move between ATS vendors. Re-discover a slug when a board returns 404 for 3 days.
- Workable's search endpoint is undocumented; treat it as a discovery aid and keep the request rate low.
- Read one board a second and scan once a day, with a real User-Agent.
- Scraping LinkedIn Jobs, Indeed or Glassdoor breaks their terms. Use the public ATS feeds.

## Verification
- The scan log shows boards read, 404s, matching jobs and signals enqueued for each run.
- 5 random signals checked by hand: the job page is live, the title matches, the date is right.
- The queue holds no signal older than its expiry.
- The weekly review reports the hiring signal's interested replies per 1,000 sends.
