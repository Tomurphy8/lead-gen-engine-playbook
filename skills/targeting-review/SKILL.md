---
name: targeting-review
description: Weekly, data-led check that outbound points at the right market. Scores each segment on fit (interested replies per 1,000 sends), need (reply rate), money (budget bands, fundraises, sales-team size), volume and market size, and lead supply, then recommends up to 3 changes for a person to approve. Use for "are we targeting the right niche", "which segment should we expand", "who has budget", "weekly targeting review", or before changing campaign allocation.
---

# Targeting Review

One question each week: is outbound pointed at the segment with the best fit, a real need, money to pay, enough
companies, and enough leads waiting? The review recommends. A person decides.

## When to Use
- Every Monday, before campaign allocation changes for the week.
- Before adding a segment, a source or a data budget.
- When someone asks where to expand or which niche answers best.

## Quick Reference
| Question | Data | Measure |
|---|---|---|
| Fit | Sequencer exports plus reply labels | Interested replies per 1,000 sends, by segment |
| Need | Same exports | Reply rate by segment |
| Money | Budget answers from qualified replies; fundraise signals; sales-team size | Can the hot leads pay your price? |
| Volume and market size | Free people-search counts of CEOs by tag and size band (cache 28 days) | Companies per segment, per size band |
| Budget signal | Sales-team band per lead (3+ reps, 1 to 2, 0) | Do companies with sales teams answer better? |
| Supply | Leads waiting per campaign; vendor credits | Can you feed the winning segment next week? |

Statistics rules:
- Fewer than 3 interested replies in a segment is noise.
- Trust a rate difference only across 200+ sends per segment.
- Judge a copy version at about 1,000 people reached.
- Tag counts are an upper bound for market size. Plan on a small share becoming leads.
- Never invent a market figure.

## Procedure
1. Export the last 7 and 28 days from the sequencer: sends, replies and reply labels by campaign and segment.
2. Build one table: segment, sends, replies, reply rate, interested, interested per 1,000, budget answers,
   leads waiting, market count.
3. Score each segment on the six questions. Mark any segment under the statistics thresholds as "too early".
4. Check proof: does your proof (a named result in the same industry) match the segment's buyers? A large market
   without proof is a capped test, never the core.
5. Write the verdict in one line: KEEP, SHIFT or TEST. Add up to 3 changes, each with the numbers behind it, and one
   risk.
6. Send the verdict to the person who owns allocation. Wait for a yes.
7. Turn the approved decision into config, never ad hoc: source shares and campaigns in `config.json`; tags and size
   ranges in the source settings; copy versions through the copy loader; daily caps in the sequencer.
8. Log the change with the numbers that justified it.
9. Any spend (credits, inboxes, data tools) gets an itemised cost table and the budget owner's yes first.

## Pitfalls
- Small samples look like winners. In one review a segment showed 38.5 interested per 1,000 on 26 sends: one reply.
  Wait for 200+ sends.
- Reply rate is not budget. Early hot leads at small companies may not afford your price. Weight the larger size
  bands and the sales-team signal.
- A segment with no proof converts worse than its size suggests. Test it small (300 to 500 sends).
- A "positive" label can include sample requests: need, not budget. Check budget answers.
- Exports may lack send dates. Use reply timestamps for 7-day counts.
- The model verdict recommends. It must not change campaigns on its own.

## Verification
- A dated report exists with all six sections and the verdict.
- Every change after a review appears in the log with its supporting numbers.
- The weekly schedule entry exists (cron line or calendar task).
