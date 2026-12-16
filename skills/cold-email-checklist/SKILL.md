---
name: cold-email-checklist
description: A 10-point cold email checklist plus house rules, deliverability rules for step 1, and personalisation rules, with a scoring script. Use every time cold email or outbound copy is written, edited, reviewed or loaded into a sequencer - new versions, follow-ups, subject lines, spintax, client sequences, LinkedIn notes.
---

# Cold Email Checklist

Every cold email scores at least 8 of 10 before it goes live. Six points are checked by
`scripts/score_email.py`; four need a person. House rules and deliverability rules apply on top and must all pass.

Source of the 10 points: a public cold email course shared on X by @coldemailchris (Oct 2026), summarised here in
our own words. Results he quotes are his own, self-reported.

## When to Use
- Before any version is loaded into the sequencer.
- When drafting follow-ups, subject lines, LinkedIn notes or client copy.
- When a version's reply rate drops: rewrite in the same structure with new wording.

## Quick Reference: the 10 points
| # | Point | How to pass | Checked by |
|---|---|---|---|
| 1 | Short | Under 65 words before the sign-off; 45 or fewer is better | script |
| 2 | A strong first offer | A free or low-cost first step that leads to the main service (sample, audit, playbook, trial) | person |
| 3 | One industry, one persona | One list = one segment and one buyer role | person |
| 4 | Easy to read | Like a text to a colleague; reading grade about 5 to 8 | script |
| 5 | Subject of 1 to 3 words, lowercase | No emoji, numbers or spam words | script |
| 6 | A first line that earns the open | The preview holds the offer, a specific pain, or a researched fact | script (presence) |
| 7 | Spintax on every sentence | One `{a|b}` block every 3 to 5 words; never spin numbers, names or variables | script |
| 8 | Proof from their industry | Same-industry proof, or none | person |
| 9 | Offer tied to a role-level pain | A problem this role has now, specific enough that few others write about it | person |
| 10 | Personalisation only where it sells | A researched fact that supports the offer; never "saw your post" | script (partly) |

## House rules
- No em or en dashes. No banned words (synergy, leverage, delve, seamless, robust, ecosystem, motion; add yours).
- Every claim traces to a source. No invented clients, numbers or results.
- An opt-out line in every email, for example `Reply "no" and we won't follow up.`
- No variable inside spintax. Variables only from the list the sequencer fills.
- No lines that describe the email to the reader or certify your own honesty. State facts and the ask.

## Deliverability rules for step 1
| Rule | Severity |
|---|---|
| No link, image or HTML in step 1 (a bare domain counts as a link) | FAIL |
| No "15 minutes", "click here" or "100% guaranteed" | FAIL |
| One spin block every 3 to 5 words | WARN |
| Short numbers: 100k, not $100,000 | WARN |
| A one-line permission ask ("mind if I send it?") over a time ask | WARN |
| Subjects of 2+ words carry a spin block | WARN |
Campaign settings: plain text, open and click tracking off, stop on reply.

## Personalisation rules
- Use AI at the data step (summarise the site, score fit, pull one fact). Keep the template fixed. No AI-written
  first lines.
- At most 5 variables an email, 3 a sentence, none twice, none inside spintax.
- Every variable needs a fill rate. Under 100%: rewrite so the sentence reads without it, or split the list.
- QA the filled emails before they send. Pause any lead with an empty variable.

## Segment research card (before segment-specific lines)
1. Reader and buyer hypothesis, tested on 5 to 10 real companies from the list.
2. At least 3 sources on the reader's problem, each with URL, date and strength (primary, vendor, opinion).
3. The closest allowed proof, with provenance checked.
4. The line, why it is true, and what reply data over the next 1,000 people would show it is wrong.
5. Confidence and what would change it.

## Procedure
1. Pick the segment and persona (point 3) and the first offer (point 2).
2. Write the first line first: it is the preview.
3. Cut to under 65 words, then try for 45.
4. Add spintax to every sentence (not to numbers, names or variables).
5. Score it:
   ```bash
   python3 scripts/score_email.py --subject "records" --body-file email.txt
   ```
   Expected: `automatic points: 6/6`, every rule PASS, no WARN lines, then four JUDGE lines. Exit code 0 means the
   automatic part passed (5+ of 6 and no FAIL).
6. Answer the four JUDGE points in writing next to the draft. Total must be 8+ of 10.
7. Show the drafts with scores to the copy owner before loading.
8. Load. Judge versions at about 1,000 people reached; never cut one earlier.

## Pitfalls
- Counting the sign-off and opt-out line in the word count: the script drops them.
- A variable inside spintax breaks the subject in some sequencers.
- A researched variable with no fallback breaks the sentence for some leads.
- Proof from another industry reads as "they did not look us up". Leave it out.
- A sample offer that asks for a reply but not a call gets replies without meetings. Pair it with a call ask after
  the yes.

## Verification
- The script prints 5/6 or 6/6 with no FAIL for every version loaded.
- The four judged points are written down.
- Fill QA shows no lead with an empty variable.
