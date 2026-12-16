---
name: ats-hiring-signals
description: Turns public job boards into dated hiring signals; use it for "who is hiring SDRs", "hiring signal", "job board leads" or an "ATS scan".
---

# ATS Hiring Signals

A company that hires for the job your product helps with usually has a budget line and a deadline for it. Public
ATS boards (Greenhouse, Lever, Ashby, Workable, SmartRecruiters) publish those jobs as JSON with no key. This skill
finds the boards, reads them daily, scores each signal and adds it to the engine queue. Each signal goes to the
hiring leader. Code: `reference/sources/ats_boards.py`. Doc: `docs/07-signals.md`.

## When to Use
- Your offer replaces, supports or speeds up a role (sales development, account executives, compliance, finance
  ops, engineering).
- A segment needs a dated reason to write ("you have 3 SDR roles open since September").
- You build a list of growing companies in a category, or of companies hiring sales staff.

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

One operator's runs scored four things:
- Open seats. More seats make a stronger signal.
- Oldest posting age. A posting open 30+ days shows that the role is hard to fill.
- A leader role in the same team. A new head often buys tools.
- Company fit.

Measured in one operator's runs (Oct to Dec 2026): 36% of companies with a GTM hiring signal and 17% with an SDR
hiring signal produced a verified lead. One hiring-signal campaign got 0 interested replies in its first sends.
Judge your own signals by interested replies per 1,000 sends. Lead yield alone does not show reply quality.

## Procedure
1. Write the role pattern: the job titles your offer touches (for example `sales development|SDR|BDR|business
   development representative`) and the titles to exclude (`intern|graduate|partner|channel` as needed).
2. Find the board slugs in the careers page URLs of your target companies. Also look in VC portfolio job boards
   and in a Workable search on the role. Store `company, domain, ats, slug` in `data/ats_boards.csv`.
3. Do a dry run from the engine folder: `python3 -m sources.ats_boards --boards data/ats_boards.csv --dry-run`.
   Expect counts of boards read, jobs seen, matching jobs and signals.
4. Do a live run once a day. Enqueue each signal through `sources.enqueue`, which dedupes and sets the expiry.
5. Route the signal to the hiring leader (head of sales for SDR roles). The title rule drops recruiter and talent
   titles.
6. Name the role and the count in one line of copy. Do not claim to know the reason for the hire.
7. Review the signal's results in the weekly targeting review: interested replies per 1,000 sends.

## Pitfalls
- A wrong slug can return HTTP 200 with zero jobs (SmartRecruiters). Probe with a company you know is hiring.
- Lever dates are epoch milliseconds; Greenhouse `updated_at` changes on edits. Use the earliest date you have.
- Evergreen postings stay open for years. Cap the age you score (for example 180 days).
- Staffing and recruiting agencies post the roles of others. Run the agency filter.
- Boards move between ATS vendors. Re-discover a slug when a board returns 404 for 3 days.
- Workable's search endpoint has no documentation. Use it only to find boards, and keep the request rate low.
- Read one board a second and scan once a day, with a real User-Agent.
- Scraping LinkedIn Jobs, Indeed or Glassdoor breaks their terms. Use the public ATS feeds.

## Verification
- The scan log shows boards read, 404s, matching jobs and signals enqueued for each run.
- A person checks 5 random signals by hand: the job page is live, the title matches and the date is correct.
- The queue holds no signal older than its expiry.
- The weekly review reports the hiring signal's interested replies per 1,000 sends.
