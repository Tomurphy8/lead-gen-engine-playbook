---
name: lead-gen-stack
description: Lists every source, finder, verifier and exclusion layer for B2B outbound with prices; use it for "find more leads" or "the campaign ran dry".
---

# Lead Gen Stack

No single source covers a market. This skill lists each layer, what it reaches, what it costs and when it runs.
The procedure builds a list from every layer, with a coverage check per layer. All prices were read on 25 Oct 2026
unless a line gives another date. Check the vendor page before any purchase. Full detail: `docs/03` to `docs/10`
of the lead-gen-engine-playbook repo.

## When to Use
- A new list, a top-up, an enrichment job or a list for a new segment.
- A campaign runs out of leads, or a segment gives few leads per 100 companies.
- You choose or buy a data, finder or verifier tool ("should we buy this data tool").
- Before any market-size claim ("the market is N companies"): count per layer first.

## Quick Reference

### The coverage rule
- Write the cell in one line: segment, persona, countries, size band, offer, target campaign.
- Every layer gets a row count or "not applicable: <reason>".
- Free layers first. Spend only on a gap the coverage check measured.
- One industry and one persona per list.
- Size band 8 to 500 staff. Buyers per company: up to 2 founders at 8 to 50; 1 founder plus 1 sales leader at 51 to 250;
  up to 2 sales leaders at 251 to 500.

### Decision table: the input you have, the tool to use
| You have | Use | Price (read 25 Oct 2026) |
|---|---|---|
| A segment, no companies | Apollo company search | Basic $65 a month, 2,500 credits; top-up $0.20 a credit (third-party) |
| A seed list of best customers | Exa search naming the seed; DiscoLike or Ocean.io lookalikes | About $0.022 a search; DiscoLike $5 per 1,000 records (14 Dec 2026); Ocean about $53 a month (third-party) |
| A written ICP, no list | Exa company search; Exa Websets when every row must pass criteria | About $0.022 per 25 companies; Websets $49 a month (third-party) |
| A regulated category | FCA, EBA, ESMA, FINTRAC registers | Free |
| A technology the buyer runs | Your own homepage scan; BuiltWith; Store Leads | Free; $295 a month; $75 a month |
| Funding as the trigger | Free funding RSS feeds, SEC Form D, Exa latest round | Free; about $0.022 a search |
| Hiring as the trigger | ATS job boards, Workable search, VC portfolio boards | Free |
| An event | Sponsor and exhibitor pages | Free |
| Local businesses | Google Places API (New) | $32 per 1,000 Text Search Pro (5,000 free a month) |
| A domain, no person | Apollo free people search, team pages, officer registers, then a paid people search | Free, then 0.02 to 0.5 credit a person |
| First name, masked last name, domain | Team pages or registers for the full name, then Icypeas | About $0.001; then $0.019 to $0.039 per found email address |
| Full name and domain | Pattern guesses with MillionVerifier, then paid finders in cost order | From $0.0039 a verifier check |
| A LinkedIn URL | Prospeo, LeadMagic, Findymail | $49 to $99 a month |
| An email address to verify | MillionVerifier, then OmniVerifier | $39 and $31 per 10,000 |
| A catch-all email address | OmniVerifier catch-all, BounceBan, Scrubby | $34 per 10,000 (third-party) to $47 a month |
| An old list | Exclusions, fresh fit check, fresh verification | $0.0039 a verifier check |

### Waterfall order (stop at the first verified email address)
1. Published email address or the domain's proven pattern.
2. Pattern guesses (first, first.last, firstlast, flast, first.l) with MillionVerifier.
3. Icypeas (accepts a first name alone).
4. Prospeo. 5. BetterContact. 6. LeadMagic. 7. Findymail. 8. Apollo reveal. (Steps 4 to 8 need a full name.)

### Keep rule
Keep "ok". Keep "catch_all" only on the domain's proven pattern, or when a finder said verified and a catch-all
check did not say undeliverable. Send catch-alls in their own campaign.

## Procedure
1. Write the cell line at the top of `<build>/README.md`.
2. Read balances from the vendor APIs (MillionVerifier credits, Apollo usage). Never estimate them.
3. Run every company layer, free first. Save `raw/<layer>.csv` with `company`, `domain`, `source`.
4. Merge and dedupe by domain; keep `n_sources` per domain.
5. Run exclusions through the shared exclusions module before any paid call.
6. Run the free fit check (homepage read).
7. Name buyers with the size-band rule from Apollo free search, team pages and officer registers. Use a paid
   people search only for fit companies with no named buyer.
8. Find email addresses with the waterfall. Write `email_source` on every row.
9. Verify within 14 days of upload. Apply the keep rule.
10. Run `python3 coverage_check.py --in raw/<layer>.csv:<layer> ... --tam <market.csv> --expect <layers>`. Paste the
    output into the README. The command must exit with code 0.
11. Name the biggest gap and the layer that closes it. If the layer costs money, write an itemised cost table.
    Stop and wait for the budget owner's yes.
12. Score the copy with `cold-email-checklist`. Tag each lead with its segment. Upload the leads through the engine.
13. Record the build: counts per layer, cost per verified lead, one log line.

## Pitfalls
- Credits run out without warning. Probe one call for HTTP 422 before a bulk job.
- Apollo free search masks last names ("Gi***t"). Never invent the rest. Accept a full name from another source
  only when it fits the mask.
- Register files keep closed firms. Count active statuses only.
- Tag counts overstate a market. In one run, about 6% of tagged firms became a lead. Quote tag counts as an upper
  bound.
- A catch-all result is not a pass. About 20% of verifier results in one ledger were catch-all.
- Data decays. 7.3% of verified email addresses failed 80 days later in one measurement. Re-verify after 14 days.
- Terms bans: LinkedIn scraping, GitHub org members, Product Hunt API, BuiltIn and Wellfound scraping, Google Maps
  scraping. A capped Sales Navigator export with human-paced delays is the one LinkedIn route.
- Namesakes and wrong domains waste spend. Read the homepage before you spend on a domain.
- Agencies pass size filters. Run the agency filter on every path.
- Never create vendor accounts or start trials. The budget owner signs up and adds the key.

## Verification
- `coverage_check.py` exits 0 and the README shows a count or "not applicable" for every layer.
- Exclusion hits are 0.
- Every email address has a verifier result dated within 14 days. 0 are invalid. Catch-alls appear only under the
  keep rule.
- 5 random rows pass a spot check: the buyer works at the company, the title is a buyer title and the domain is the
  company's own.
- The README records cost per verified lead.
- 48 hours after the first sends, bounces are under 2%. Above 2%, pause the campaign and re-verify.
