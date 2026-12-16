# 09 API setup

You get a tested key for each API before any job calls it. Every API follows the same setup: sign up, store the
key in an environment variable, run the test call and compare the answer.

In this doc:

- [Company and people search](#company-and-people-search)
- [Email finders](#email-finders)
- [Verification and the sequencer](#verification)
- [Fit check model and alerts](#fit-check-model)
- [After the keys](#after-the-keys)

## Before you start

1. Copy `reference/.env.example` to `reference/.env` and run `chmod 600 .env`.
2. Load it into your shell for the test calls: `set -a; . ./.env; set +a`.
3. Run each test call once. Expect the answer shape shown. Fix a key before you wire it in.
4. Let a person with authority to buy create each vendor account and accept each vendor's terms. Agents never sign
   up.

The endpoints come from vendor docs read between October and December 2026 (dates per block). Vendors change them,
so read the docs page before the first live call. Prices are in doc 10.

A few vendors take the key as a query parameter. For those, the test calls read the key from a file descriptor with
`--data-urlencode name@<(printf '%s' "$VAR")`. The key then stays out of the process list and out of shell history.

---

## Company and people search

### Apollo

- **Role:** company search by tag, size and country (credits); free people search for names, titles and masked
  last names; email reveal as the last waterfall step (credits).
- **Sign up:** https://www.apollo.io
- **Start on:** the free plan, to use the free people search. Move to Basic ($65 a month, or $49 a month on
  annual, 2,500 credits; third-party summaries, Oct 2026) when company search or reveals earn their cost.
- **Key:** Settings, then Integrations, then API. Create a key.
- **Env:** `APOLLO_API_KEY`
- **Test (free people search, no credits in Oct 2026):**
  ```bash
  curl -s https://api.apollo.io/api/v1/mixed_people/api_search \
    -H "x-api-key: $APOLLO_API_KEY" -H "Content-Type: application/json" \
    -d '{"q_organization_domains_list":["example.com"],"person_seniorities":["founder","c_suite"],"page":1,"per_page":10}'
  ```
- **Expect:** `{"people":[{"id":"...","first_name":"...","last_name_obfuscated":"Gi***t","title":"...","has_email":true,...}],"total_entries":12}`
- **Rate limits:** per plan, per minute, hour and day; your account's API usage page shows them.
- **Gotchas:** with no credits left, company search, enrich, reveal and job postings answer HTTP 422. Some searches
  that you expect to be free use credits. Run one call and read the credit balance before a bulk job. The free
  search masks last names (doc 04). Tag counts overstate a market (doc 03).

### Exa

- **Role:** company search from a written ICP, lookalikes of a seed company, latest funding round per company.
- **Sign up:** https://exa.ai
- **Start on:** the free tier ($10 of usage a month, plus a one-time $10 bonus; read 25 Oct 2026).
- **Key:** the dashboard, API keys.
- **Env:** `EXA_API_KEY`
- **Test:**
  ```bash
  curl -s https://api.exa.ai/search -H "x-api-key: $EXA_API_KEY" -H "Content-Type: application/json" \
    -d '{"query":"payment orchestration platforms for mid-market merchants","type":"auto","numResults":5,"category":"company"}'
  ```
- **Expect:** `{"requestId":"...","results":[{"id":"...","title":"...","url":"https://..."}],"costDollars":{"total":0.007}}`
- **Rate limits:** 10 requests a second.
- **Gotchas:** `category: "company"` rejects `startPublishedDate` with HTTP 400. Filter on the round date in the
  answer. With no credits left, the API answers 402. Websets bill separately from search.

### AI Ark

- **Role:** people search that returns full names, used to fill masked last names (route B, doc 04).
- **Sign up:** https://ai-ark.com
- **Start on:** the free 100 credits a month. $49 a month buys 5,000.
- **Key:** account settings, developer portal.
- **Env:** `AIARK_API_KEY`
- **Test (docs read 12 Dec 2026):**
  ```bash
  curl -s https://api.ai-ark.com/api/developer-portal/v1/people -H "X-TOKEN: $AIARK_API_KEY" \
    -H "Content-Type: application/json" \
    -d '{"account":{"domain":{"any":{"include":["example.com"]}}},"contact":{"experience":{"current":{"title":{"any":{"include":{"mode":"SMART","content":["founder","ceo"]}}}}}},"page":0,"size":5}'
  ```
- **Expect:** `{"content":[{"id":"...","profile":{"first_name":"...","last_name":"...","title":"..."},"link":{"linkedin":"..."}}],"trackId":"..."}`
- **Rate limits:** 5 requests a second.
- **Gotchas:** 0.5 credit for each person returned, with or without an email. Cap the page size and the daily calls.

### DiscoLike

- **Role:** lookalike companies from up to 10 seed domains; one company profile by domain.
- **Sign up:** https://discolike.com
- **Start on:** pay as you go ($5 per 1,000 new records; docs read 14 Dec 2026) or Starter ($99 a month, 28,000
  records).
- **Key:** account dashboard.
- **Env:** `DISCOLIKE_API_KEY`
- **Test:**
  ```bash
  curl -s "https://api.discolike.com/v1/discover?domain=example.com&max_records=5" -H "x-discolike-key: $DISCOLIKE_API_KEY"
  ```
- **Expect:** a JSON array of `{"domain":"...","name":"...","similarity":87}`; headers `X-Total-Count` and
  `X-Applied-Filters`.
- **Gotchas:** DiscoLike bills per new record. It prices the request at `max_records` before it runs and answers 403
  `INSUFFICIENT_BALANCE` when the balance does not cover it. The API rejects unknown parameter names. Pass up to 100
  known domains in `exclude_domain` so you do not pay for companies you hold.

### Ocean.io

- **Role:** lookalike companies from seed domains.
- **Sign up:** https://www.ocean.io
- **Start on:** the smallest credit pack (third-party: about $0.071 a credit from 750 credits).
- **Env:** `OCEAN_API_KEY`
- **Test (docs read 12 Dec 2026):**
  ```bash
  curl -s https://api.ocean.io/v3/search/companies -H "X-Api-Token: $OCEAN_API_KEY" -H "Content-Type: application/json" \
    -d '{"companiesFilters":{"lookalikeDomains":["example.com"]},"size":5}'
  ```
- **Expect:** `{"companies":[{"company":{"domain":"...","name":"..."},"relevance":"A"}],"total":...,"creditsUsed":1}`
- **Gotchas:** 0.2 credits a result.

### BuiltWith

- **Role:** companies by technology; technology on one domain.
- **Sign up:** https://builtwith.com. Basic $295 a month. Single-site lookups on the website are free.
- **Env:** `BUILTWITH_API_KEY`
- **Test (Domain API, 1 credit):**
  ```bash
  curl -s -G https://api.builtwith.com/v27/api.json --data-urlencode KEY@<(printf '%s' "$BUILTWITH_API_KEY") \
    --data-urlencode "LOOKUP=example.com" --data-urlencode "NOPII=yes" --data-urlencode "NOMETA=yes"
  ```
- **Expect:** `{"Results":[{"Result":{"Paths":[{"Technologies":[{"Name":"...","Tag":"..."}]}]}}],"Errors":[]}`
- **Gotchas:** the API version number in the path changes (v27 in the 12 Dec 2026 docs). Read the docs for the
  current one. The Lists API (all sites running a tool) needs a paid plan. The free API returns tag counts only.

### UK Companies House

- **Role:** company search, status and officers (full names with role and resigned date).
- **Sign up:** https://developer.company-information.service.gov.uk. Register, create an application, add a REST
  API key.
- **Start on:** free.
- **Env:** `COMPANIES_HOUSE_API_KEY`
- **Test:**
  ```bash
  curl -s -H "Authorization: Basic $(printf '%s:' "$COMPANIES_HOUSE_API_KEY" | base64)" \
    "https://api.company-information.service.gov.uk/search/companies?q=example&items_per_page=3"
  ```
- **Expect:** `{"items":[{"title":"...","company_number":"...","company_status":"active","company_type":"ltd"}],"total_results":...}`
- **Rate limits:** 600 calls per 5 minutes.
- **Gotchas:** auth is HTTP Basic, with the key as the user name and an empty password. The test call builds that
  header. `company_type` tells you whether PECR treats the firm as a corporate subscriber (doc 08).

### SEC EDGAR (Form D)

- **Role:** US private raises with executive officers; a funding signal and a name source.
- **Sign up:** none. Declare a User-Agent with a contact.
- **Env:** `LEAD_ENGINE_USER_AGENT`
- **Test (the daily form index):**
  ```bash
  curl -s -A "$LEAD_ENGINE_USER_AGENT" "https://www.sec.gov/Archives/edgar/daily-index/2026/QTR4/form.20261201.idx" | grep -E "^D " | head
  ```
- **Expect:** fixed-width lines: form type, company name, CIK, date filed, file path. Each Form D filing folder
  holds a `primary_doc.xml` with `relatedPersonsList`.
- **Rate limits:** under 10 requests a second.
- **Gotchas:** many Form D filers are pooled investment funds. Drop them by industry group. No index file exists
  for weekends and holidays.

### Licence registers (FCA, ESMA, FINTRAC, EBA)

- **Role:** newly authorised payment, e-money and crypto firms (doc 03).
- **Sign up:** none.
- **Test:**
  ```bash
  curl -s "https://www.esma.europa.eu/sites/default/files/2024-12/CASPS.csv" | head -3
  curl -s "https://fintrac-canafe.canada.ca/msb-esm/reg-eng.csv" | head -c 400
  curl -s "https://euclid.eba.europa.eu/register/api/filemetadata"
  ```
- **Expect:** CSV headers (ESMA: `ae_competentAuthority,ae_homeMemberState,ae_lei_name,...`); for EBA, JSON naming
  the latest zip.
- **Gotchas:** files move. The ESMA folder name is a date. If the file answers 404, scrape the link from the MiCA
  page. FINTRAC is cp1252 with header cells that span lines. The FCA's official API needs a free key and has no
  date filter. Use the daily CSVs.

### ATS job boards

- **Role:** hiring signals (doc 07).
- **Sign up:** none.
- **Test:** replace `<board_slug>` with a company's board name from its careers page URL.
  ```bash
  curl -s "https://boards-api.greenhouse.io/v1/boards/<board_slug>/jobs" | head -c 300
  curl -s "https://api.lever.co/v0/postings/<board_slug>?mode=json" | head -c 300
  curl -s "https://api.ashbyhq.com/posting-api/job-board/<board_slug>" | head -c 300
  curl -s "https://jobs.workable.com/api/v1/jobs?query=account%20executive" | head -c 300
  ```
- **Expect:** JSON job lists (`jobs[]` on Greenhouse and Ashby, a top-level array on Lever).
- **Gotchas:** a wrong slug can return 200 with zero jobs (SmartRecruiters). Workable's search is undocumented.
  Read one board a second at most.

### Google Places API (New)

- **Role:** local businesses with website and phone, for local-business markets.
- **Sign up:** Google Cloud console. Create a project and enable "Places API (New)". Create an API key and restrict
  it to that API. Set a budget alert.
- **Env:** `GOOGLE_PLACES_API_KEY`
- **Test:**
  ```bash
  curl -s https://places.googleapis.com/v1/places:searchText -H "Content-Type: application/json" \
    -H "X-Goog-Api-Key: $GOOGLE_PLACES_API_KEY" \
    -H "X-Goog-FieldMask: places.id,places.displayName,places.websiteUri,places.nationalPhoneNumber" \
    -d '{"textQuery":"commercial cleaning companies in Leeds","pageSize":5}'
  ```
- **Expect:** `{"places":[{"id":"...","displayName":{"text":"..."},"websiteUri":"...","nationalPhoneNumber":"..."}]}`
- **Gotchas:** the field mask sets the price tier. `websiteUri` moves Text Search to a higher SKU (doc 03). 60
  results at most across pages.

### Firecrawl

- **Role:** reads a page in a real browser when a plain fetch returns too little text (script-heavy homepages).
- **Sign up:** https://www.firecrawl.dev. Free 1,000 credits a month (pricing page, 14 Dec 2026).
- **Env:** `FIRECRAWL_API_KEY`
- **Test:**
  ```bash
  curl -s https://api.firecrawl.dev/v2/scrape -H "Authorization: Bearer $FIRECRAWL_API_KEY" -H "Content-Type: application/json" \
    -d '{"url":"https://example.com","formats":["markdown"],"onlyMainContent":true}'
  ```
- **Expect:** `{"success":true,"data":{"markdown":"...","metadata":{"title":"...","statusCode":200}}}`
- **Gotchas:** 1 credit a page, charged on 403 and 404 pages too. Send the page URL only, with no query string.

### DefiLlama

- **Role:** on-chain TVL signals (doc 07).
- **Sign up:** none.
- **Test:** `curl -s https://api.llama.fi/protocols | head -c 400`
- **Expect:** a JSON array of protocols with `name`, `url`, `tvl`, `change_1d`, `change_7d`.

---

## Email finders

### Icypeas

- **Role:** waterfall step 3; the one finder in this list that accepts a first name and a domain with no last name.
- **Sign up:** https://www.icypeas.com. 50 free trial credits.
- **Start on:** Basic ($19 for 1,000 credits) or Premium ($39 for 4,000) (vendor page, 17 Nov 2026). Credits never
  expire (vendor).
- **Key:** account settings, API.
- **Env:** `ICYPEAS_API_KEY`
- **Test (async: submit, then read):**
  ```bash
  curl -s https://app.icypeas.com/api/email-search -H "Authorization: $ICYPEAS_API_KEY" -H "Content-Type: application/json" \
    -d '{"firstname":"Jane","lastname":"","domainOrCompany":"example.com"}'
  # take item._id from the answer, then:
  curl -s https://app.icypeas.com/api/bulk-single-searchs/read -H "Authorization: $ICYPEAS_API_KEY" \
    -H "Content-Type: application/json" -d '{"id":"<item_id>"}'
  ```
- **Expect:** first call `{"success":true,"item":{"_id":"...","status":"NONE"}}`; read call
  `{"items":[{"status":"FOUND","results":{"emails":[{"email":"...","certainty":"ultra_sure"}]}}]}`.
- **Rate limits:** email-search 10 a second; bulk 1 a second up to 5,000 rows; result reads 30 a minute;
  find-people 30 a second (vendor page, 17 Nov 2026).
- **Gotchas:** poll until the status leaves NONE, SCHEDULED and IN_PROGRESS. Charged only on found. Keep only
  `ultra_sure`, `sure` or `probable`, then verify.

### Prospeo

- **Role:** a full-name finder; also a people search.
- **Sign up:** https://prospeo.io. The free 100 credits a month do not include the Enrich API (17 Nov 2026).
- **Start on:** Starter ($49 a month, 2,000 credits; credits expire at renewal).
- **Env:** `PROSPEO_API_KEY`
- **Test:**
  ```bash
  curl -s https://api.prospeo.io/enrich-person -H "X-KEY: $PROSPEO_API_KEY" -H "Content-Type: application/json" \
    -d '{"only_verified_email":true,"data":{"first_name":"Jane","last_name":"Doe","company_website":"example.com"}}'
  ```
- **Expect:** `{"error":false,"person":{"email":{"email":"...","status":"VERIFIED"}}}`; a miss is HTTP 400 with
  `error_code` `NO_MATCH` and costs nothing.
- **Rate limits:** Starter 5 a second, 300 a minute, 2,000 a day.

### Findymail

- **Role:** a full-name finder with the highest coverage in most published tests; also takes a LinkedIn URL.
- **Sign up:** https://www.findymail.com. 10 free credits.
- **Start on:** Basic ($49, 1,000 finder credits) or Starter ($99, 5,000) (17 Nov 2026). Credits roll over up to 2x.
- **Env:** `FINDYMAIL_API_KEY`
- **Test:**
  ```bash
  curl -s https://app.findymail.com/api/search/name -H "Authorization: Bearer $FINDYMAIL_API_KEY" \
    -H "Content-Type: application/json" -d '{"name":"Jane Doe","domain":"example.com"}'
  ```
- **Expect:** `{"contact":{"name":"Jane Doe","email":"...","domain":"example.com"}}`
- **Rate limits:** 300 simultaneous requests (vendor docs).
- **Gotchas:** 402 not enough credits, 423 subscription paused, 429 with `retry_after`.

### BetterContact

- **Role:** a full-name finder that runs its own waterfall of 20+ providers (vendor reports).
- **Sign up:** https://bettercontact.rocks. 50 trial credits.
- **Start on:** Pro 1K ($49 a month for 1,000 credits).
- **Env:** `BETTERCONTACT_API_KEY`
- **Test (async):**
  ```bash
  curl -s https://app.bettercontact.rocks/api/v2/async -H "X-API-Key: $BETTERCONTACT_API_KEY" -H "Content-Type: application/json" \
    -d '{"data":[{"first_name":"Jane","last_name":"Doe","company_domain":"example.com"}],"enrich_email_address":true,"enrich_phone_number":false}'
  curl -s https://app.bettercontact.rocks/api/v2/async/<id> -H "X-API-Key: $BETTERCONTACT_API_KEY"
  ```
- **Expect:** submit returns `{"id":"..."}`; the poll returns 202 while it runs, then `{"status":"terminated","data":[{"contact_email_address":"...","contact_email_address_status":"deliverable"}],"credits_consumed":1}`.
- **Rate limits:** 100 requests a minute on Starter, 200 on Pro.
- **Gotchas:** a retried submit is charged again. Drop `undeliverable` and `not_found`.

### LeadMagic

- **Role:** a full-name finder; also mobile numbers.
- **Sign up:** https://leadmagic.io. No free credits.
- **Start on:** Essential ($99 a month, 5,000 credits; rollover up to 2x).
- **Env:** `LEADMAGIC_API_KEY`
- **Test:**
  ```bash
  curl -s https://api.leadmagic.io/v1/people/email-finder -H "X-API-Key: $LEADMAGIC_API_KEY" -H "Content-Type: application/json" \
    -d '{"first_name":"Jane","last_name":"Doe","domain":"example.com"}'
  ```
- **Expect:** `{"email":"...","status":"valid","credits_consumed":1}`
- **Rate limits:** email finder 300 a minute on Essential.
- **Gotchas:** a 429 is not charged. Leave `allow_domain_mismatch` off.

---

## Verification

### MillionVerifier

- **Role:** the first verifier check on every email address, inside the guess loop.
- **Sign up:** https://www.millionverifier.com. Small free trial credit.
- **Start on:** the 10,000-check pack ($39; read 25 Oct 2026).
- **Key:** dashboard, API.
- **Env:** `MILLIONVERIFIER_API_KEY`
- **Test:**
  ```bash
  curl -s -G https://api.millionverifier.com/api/v3/credits --data-urlencode api@<(printf '%s' "$MILLIONVERIFIER_API_KEY")
  curl -s -G https://api.millionverifier.com/api/v3/ --data-urlencode api@<(printf '%s' "$MILLIONVERIFIER_API_KEY") \
    --data-urlencode "email=someone@example.com" --data-urlencode "timeout=10"
  ```
- **Expect:** `{"credits":9876}`; then `{"email":"someone@example.com","result":"invalid","resultcode":...,"free":false,"role":false,"credits":9875}`
- **Gotchas:** the key travels in the query string. Never log full URLs (`common.redact` strips keys from errors).
  Unknown and unresolved catch-all answers are not charged (vendor).

### OmniVerifier

- **Role:** fallback for unknown answers; catch-all checks.
- **Sign up:** https://www.omniverifier.com
- **Start on:** pay as you go ($31 per 10,000) or $49 a month for 50,000.
- **Env:** `OMNIVERIFIER_API_KEY`
- **Test:**
  ```bash
  curl -s https://api.omniverifier.com/v1/validate/email/check -H "x-api-key: $OMNIVERIFIER_API_KEY" \
    -H "Content-Type: application/json" -d '{"email":"someone@example.com"}'
  ```
- **Expect:** JSON with a status field; read the docs for the full status list.
- **Gotchas:** deliverability credits and catch-all credits are separate balances. Check both.

---

## Sequencer

### Smartlead

- **Role:** sends the sequences; holds campaigns, the global block list and the reply inbox.
- **Sign up:** https://www.smartlead.ai. Plans $39 to $94 a month covered one small team's needs (read Jul 2026).
- **Key:** Settings, API key.
- **Env:** `SMARTLEAD_API_KEY`
- **Test (list campaigns):**
  ```bash
  curl -s -G https://server.smartlead.ai/api/v1/campaigns --data-urlencode api_key@<(printf '%s' "$SMARTLEAD_API_KEY") | head -c 400
  ```
- **Expect:** a JSON array of campaigns with `id`, `name`, `status`.
- **Upload:** `POST /api/v1/campaigns/{campaign_id}/leads` with up to 100 leads, and settings that keep the
  global block list, the unsubscribe list and cross-campaign dedupe on (`reference/lead_engine.upload`).
- **Gotchas:** each plan has a contact storage limit. Archive finished leads before you delete them. Keep open and
  click tracking off for cold email. Create new campaigns as drafts. A person starts them.

---

## Fit check model

### Anthropic or OpenRouter

- **Role:** reads a homepage and answers whether the company fits your ICP, as JSON. It writes no copy facts.
- **Sign up:** https://console.anthropic.com or https://openrouter.ai. Set a monthly spend limit on the account.
- **Env:** `ANTHROPIC_API_KEY` or `OPENROUTER_API_KEY`
- **Test (Anthropic Messages API):**
  ```bash
  curl -s https://api.anthropic.com/v1/messages -H "x-api-key: $ANTHROPIC_API_KEY" -H "anthropic-version: 2023-06-01" \
    -H "content-type: application/json" \
    -d '{"model":"<a small model id from the provider model list>","max_tokens":100,"messages":[{"role":"user","content":"Reply with the JSON {\"ok\": true}"}]}'
  ```
- **Expect:** `{"content":[{"type":"text","text":"{\"ok\": true}"}],...}`
- **Gotchas:** pick the smallest model that passes a 50-company hand-labelled test. Treat an empty or unparseable
  answer as an error, never as "not fit". Stop lead jobs when model credit falls below a floor, so reply handling
  keeps running.

---

## Alerts

### Telegram

- **Sign up:** message @BotFather in Telegram, send `/newbot`, copy the token. Send any message to your bot, then
  read your chat id from `getUpdates`.
- **Env:** `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`
- **Test:**
  ```bash
  curl -s "https://api.telegram.org/bot$TELEGRAM_BOT_TOKEN/getUpdates" | head -c 400
  curl -s "https://api.telegram.org/bot$TELEGRAM_BOT_TOKEN/sendMessage" -d "chat_id=$TELEGRAM_CHAT_ID" -d "text=lead engine test"
  ```
- **Expect:** `{"ok":true,"result":{...}}`

### Slack

- **Sign up:** create a Slack app and enable Incoming Webhooks. Add one webhook to your alerts channel.
- **Env:** `SLACK_WEBHOOK_URL` (the URL is the secret, so keep it in `.env` only)
- **Test:**
  ```bash
  curl -s -X POST -H "Content-Type: application/json" -d '{"text":"lead engine test"}' "$SLACK_WEBHOOK_URL"
  ```
- **Expect:** `ok`

---

## After the keys

```bash
cd reference
python3 lead_engine.py status        # every key you added shows "set"
python3 verify.py credits            # a number, not an error
```

Record each account in a short register: vendor, plan, monthly cost, renewal date, owner, where the key lives. Rotate
a key at once if it ever appears in a log, a chat or a commit.
