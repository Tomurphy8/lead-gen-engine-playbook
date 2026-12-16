# 04 People sources

A company list is worth nothing until it names the person who owns the problem. This doc covers where names come
from, the masked-last-name problem that silently breaks most finders, and the rules that stop the engine from
emailing the wrong person.

## The sources, cheapest first

| Source | Returns | Cost (read 25 Oct 2026) | Notes |
|---|---|---|---|
| Apollo free people search (`/mixed_people/api_search`) | First name, title, seniority, masked last name ("Gi***t"), `has_email`, `total_entries`, `last_refreshed_at` | Free. It answered with 0 credits in Oct 2026 | No full last name, no email. The organisation object holds only the name and has-flags |
| Apollo people match (`/people/match`) | Full name, email, `email_status` | 1 credit | The last paid step of the waterfall |
| The company's team, about and leadership pages | Named founders and sales leaders with titles | About $0.001 a company with a light model to extract names (estimate) | `reference/people.py` has a regex starting point. Replace it with a model call that returns JSON |
| Officer registers | Full names with role and appointment dates | Free | UK Companies House (free key, 600 calls per 5 min), SEC Form D related persons, France recherche-entreprises, Norway Brreg |
| LinkedIn Sales Navigator | Names, titles, profile URLs; no emails | Core $119.99 a month | Export at most about 10 pages (250 rows) a run, with human-paced delays. LinkedIn's terms ban scraping; keep the caps |
| Icypeas find-people | Full names by company site and title | 0.02 credit a result (vendor docs) | Cheapest route to full names when the key is set |
| Prospeo search-person | Full names | 1 credit per 25-result page | Emails need a second call |
| AI Ark people search | Full names, titles, LinkedIn URLs | 0.5 credit a person returned (docs read 12 Dec 2026) | Free 100 credits a month. Use it for names only, then run your own waterfall |
| GetLeads colleagues lookup | Names and work emails by domain and titles | $497 a month flat (from its docs) | Charged per item, match or no match, on credit plans |
| Clay | A waterfall across many providers | Free 100 credits a month; Launch $167 a month | Probe 3 leads first to price a run; an empty account returns "None Found" on every row |

## The masked-last-name problem

Apollo's free people search is the best free source of names and titles, and it hides the last name: "Gi***t".
Most email finders (Findymail, LeadMagic, BetterContact, Prospeo, Apollo reveal) need a full last name. So a
waterfall built on the free search can pass every test and still never run its paid steps.

One operator found exactly this in December 2026: the paid finder step had run 0 times in 40 engine runs, because
its input check required a full last name that the free search never supplied. The fix is to fill the last name
from another source before the paid steps, and to count how often each step runs.

Two routes close the gap:

| Route | How | Risk | Measured (one pilot, Dec 2026) |
|---|---|---|---|
| B (preferred): find the full name | Team pages, officer registers, or a paid people search (AI Ark, Icypeas find-people, Prospeo). Accept the name only when it fits the mask | Low, when the mask check holds | AI Ark name, then the engine's own pattern guess: a verified address at 4 of 10 companies |
| A (fallback): a finder that takes a first name | Icypeas accepts a first name and a domain with no last name | Higher: a namesake at the same company | Icypeas with a first name only: a verified address at 3 of 13 companies |

Across both routes, 5 of 20 fit companies that the free path had left with no lead got a verified founder email.

### The mask check

Accept a full last name from another source only when it starts with the shown letters and ends with the shown
letter. "Gi***t" accepts "Gilbert" and rejects "Gibson". Never invent the hidden letters. For route A, keep the
answer only when the address carries the first name and fits the mask's initial.

```python
from waterfall import full_last_matches
full_last_matches("Gi***t", "Gilbert")   # True
full_last_matches("Gi***t", "Gibson")    # False
```

## Who to pick

`reference/people.py` applies the size-band rule from doc 03.

| Staff | Pick |
|---|---|
| 8 to 50 | Up to 2 founders or CEOs |
| 51 to 250 | 1 founder plus 1 sales leader |
| 251 to 500 | Up to 2 sales leaders; 1 founder only when no sales leader is known |

Founder titles: CEO, chief executive, founder, co-founder, managing director, owner. Sales leader titles: chief
revenue officer, VP sales, head of sales, sales director, head of growth, head of business development, chief
commercial officer.

Drop these titles on every path: investor, board, advisor, intern, assistant, recruiter, talent, former, chief of
staff. Drop role mailboxes (info@, support@, careers@) and free mailbox domains.

If your offer sells to a specific function (finance, security, operations), change the title rules and keep the
size logic: the smaller the company, the more senior the right first contact.

## Officer registers in practice

UK Companies House (free key):

```bash
curl -s -H "Authorization: Basic $(printf '%s:' "$COMPANIES_HOUSE_API_KEY" | base64)" \
  "https://api.company-information.service.gov.uk/search/companies?q=example%20payments&items_per_page=5"
curl -s -H "Authorization: Basic $(printf '%s:' "$COMPANIES_HOUSE_API_KEY" | base64)" \
  "https://api.company-information.service.gov.uk/company/00000000/officers?items_per_page=100"
```

The officers answer holds `name` ("DOE, Jane Mary"), `officer_role`, `appointed_on` and `resigned_on`. Use the
resigned date: it catches people who left, the main source of stale contacts. Email executive officers only.
Registers also list non-executive and nominee directors who will not buy anything.

SEC Form D (no key): EDGAR asks every client to declare a User-Agent with a contact. Stay under 10 requests a second.
The `relatedPersonInfo` block lists executive officers and directors. Drop pooled investment funds by industry group
first.

## Pitfalls

- First-name-only lookups can return a namesake. Use them only when route B fails, and keep the verifier gate.
- People change jobs. Clay and other enrichment tools match a person at their current employer, so an old export
  surfaces job changes. Flag them; a job change can be a signal (doc 07).
- The same phone number returned for people at several companies is a provider artefact. Drop it.
- Apollo's free search counts are useful for sizing and for counting a company's SDRs (a budget signal), and they
  overstate the reachable list (doc 03 pitfall).
- Register names are personal data under GDPR. Doc 08 covers the legitimate-interest note and the opt-out.
- Sales Navigator exports: never raise the page cap or run many exports a day. Spot-check name matches against your
  CRM before a campaign; nickname variants cause false "new" rows.
