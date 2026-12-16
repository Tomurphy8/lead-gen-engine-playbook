---
name: targeting-review
description: Scores each outbound segment weekly on fit, need, money, market size and lead supply; use it for "are we targeting the right niche".
---

# Targeting Review

Each week, score every segment on fit, need, money to pay, number of companies and leads waiting. The review
recommends up to 3 changes, and a person approves or rejects them.

## When to Use
- Every Monday, before campaign allocation changes for the week ("weekly targeting review").
- Before adding a segment, a source or a data budget.
- When someone asks where to expand ("which segment should we expand", "who has budget") or which niche answers
  best.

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
4. Check that your proof (a named result in the same industry) matches the segment's buyers. Run a large market
   without proof as a capped test.
5. Write the verdict in one line: KEEP, SHIFT or TEST. Add up to 3 changes, each with the numbers behind it, and one
   risk.
6. Send the verdict to the person who owns allocation. Wait for a yes.
7. Write the approved decision into the config:
   - Source shares and campaigns go in `config.json`.
   - Tags and size ranges go in the source settings.
   - Copy versions go through the copy loader.
   - Daily caps go in the sequencer.
8. Log the change with the numbers that justified it.
9. Before any spend (credits, inboxes, data tools), write an itemised cost table and get the budget owner's yes.

## Pitfalls
- Small samples look like winners. In one review a segment showed 38.5 interested per 1,000 on 26 sends. That rate
  came from one reply. Wait for 200+ sends.
- A high reply rate does not show budget. Early hot leads at small companies may not be able to pay your price.
  Weight the larger size bands and the sales-team signal.
- A segment with no proof converts worse than its size suggests. Test it small (300 to 500 sends).
- A "positive" label can include sample requests, which show need and say nothing about budget. Check budget
  answers.
- Exports may lack send dates. Use reply timestamps for 7-day counts.
- The model verdict is a recommendation. The model does not change campaigns on its own.

## Verification
- A dated report exists with all six sections and the verdict.
- Every change after a review appears in the log with its supporting numbers.
- The weekly schedule entry exists (cron line or calendar task).
