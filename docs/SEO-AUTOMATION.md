# Nova Kingdom Rentals — SEO automation

Everything runs free in GitHub Actions. Hostinger hosting, the GitHub → Hostinger
deployment, DNS and the existing contact-form workflow are untouched.

## What happens automatically

| When | Workflow | What it does |
|---|---|---|
| You (or Claude) rebuild the site | `scripts/generate_static_route_html.py` | Rebuilds pages, updates the `llms.txt` catalogue, regenerates `sitemap.xml`, stamps each page with a content fingerprint, writes `/nk-build.json`, then **refuses to finish if there is a critical SEO problem**. |
| Pull request / push to `main` | `seo-validate.yml` | Scenario tests, sitemap up-to-date check, full technical validation (critical vs warning), duplicate/thin report, real-browser render check incl. slow and failed page data. |
| Push to `main` | `seo-deploy-indexnow.yml` | Waits until Hostinger has actually published the build, verifies each changed page live, then submits **only changed URLs** to IndexNow. Submits the sitemap to Search Console only if its URL list changed. |
| Daily 10:23 UTC | `seo-daily.yml` | Sampled live health check, local audit, retries pending IndexNow URLs, Search Console sitemap status + performance + URL inspection of new / changed / problem / recently-fixed pages, issue tracking, daily status report, and — only when there is something repairable — starts the Claude auto-repair. |
| Mondays 11:47 UTC | `seo-weekly.yml` | Full live crawl, technical + content audit, browser check, Search Console performance, **inspection of every sitemap URL** (within Google's quota), weekly report (emailed via the status issue), Claude proposals for content problems. |
| When the tracker asks | `seo-auto-repair.yml` | Claude Code investigates and fixes technical problems on a `seo-fix/*` branch → full test suite → pull request → merges **only** low-risk categories you approved; everything else waits for you. |

Reports: each run's **Summary** tab and downloadable **artifacts**; weekly reports are also kept
in the `seo-state` branch under `reports/`. Problems open/update one GitHub issue labelled
`seo-alert` (GitHub emails you), and failed runs email you automatically.

## How changes are detected (no unnecessary submissions)

- Every page has a content fingerprint of its *meaningful* content (title, description,
  canonical, robots, structured data, visible text, links, images). Script/version bumps
  and deployments don't change it.
- `sitemap.xml` `lastmod` only changes when that page's fingerprint changes. New pages get
  today's date; deleted, redirected, noindexed or non-canonical pages drop out automatically.
- IndexNow state (`submitted.json`, `pending.json`, `log.jsonl`) lives in the `seo-state`
  branch, which Hostinger never deploys. A README-only change submits nothing.

## Deployment-aware submissions

1. Push reaches `main`. 2. Workflow computes which URLs' fingerprints differ from the last
successful submission. 3. Polls `https://novakingdomrentals.com/nk-build.json` (cache-busted)
until it shows the new build (up to 30 min). 4. Checks the live sitemap lists the new
URLs, the key file is live, and each page is live with the new fingerprint
(`<meta name="nk-fp">`, which survives compression/minification) and no noindex;
removed pages must return 404/410 or a redirect. 5. Submits only verified URLs (batches of
1,000; HTTP 200/202 = success; retries 429/5xx). 6. Anything not verified or failed stays
pending and is retried by the daily run. If the deploy never shows up, nothing is
submitted and an alert issue is opened.

IndexNow key: `bf615d4c659343c7735cd6af751cd183` (public by design) at
`https://novakingdomrentals.com/bf615d4c659343c7735cd6af751cd183.txt`.
First run announces core pages + pages changed in the last 30 days only; the rest is
recorded as the baseline.

## One-time setup: connect Google Search Console (optional but recommended)

Without this, everything else still works; the reports just show "Search Console not connected".

**Option A — service account key (simplest, ~10 minutes)**
1. Go to https://console.cloud.google.com → create a project (e.g. `nkr-seo`).
2. *APIs & Services → Library* → search **Google Search Console API** → **Enable**.
3. *IAM & Admin → Service Accounts → Create service account*, name `nkr-seo-automation`
   (no roles needed) → Done.
4. Open it → *Keys → Add key → Create new key → JSON* → a file downloads.
5. In Search Console (https://search.google.com/search-console) → your
   novakingdomrentals.com property → *Settings → Users and permissions → Add user* →
   paste the service account email (…@nkr-seo.iam.gserviceaccount.com) →
   permission **Full** (needed to submit the sitemap and for URL Inspection of every page).
6. In GitHub: repository *Settings → Secrets and variables → Actions → New repository secret*
   - Name: `GSC_SERVICE_ACCOUNT_KEY`
   - Value: paste the **entire** contents of the JSON file → *Add secret*. Then delete the
     downloaded file from your computer.
7. Optional: *Variables* tab → `GSC_SITE` = `sc-domain:novakingdomrentals.com` (domain
   property) or `https://novakingdomrentals.com/` (URL-prefix property). If unset, the
   script finds whichever property the account can see.
8. Run *Actions → SEO daily health check → Run workflow* to confirm.

**Option C — owner sign-in token (use this if Search Console says "email not found" for the
service account; a known Google issue with newly created service accounts).** Create an OAuth
client in Google Cloud, use the OAuth 2.0 Playground with your own client to authorise the scope
`https://www.googleapis.com/auth/webmasters` as the Search Console owner, then save
`{"type":"authorized_user","client_id":"…","client_secret":"…","refresh_token":"…"}` as the
repository secret `GSC_OAUTH_JSON`. When set, it is used instead of the service account.

**Option B — keyless (Workload Identity Federation)**: create a workload identity pool +
GitHub provider for `booknovakingdom-ops/nova-kingdom-rentals-dist`, allow it to impersonate
the service account, then set repository *variables* `GCP_WORKLOAD_IDENTITY_PROVIDER`
(`projects/…/locations/global/workloadIdentityPools/…/providers/…`) and
`GCP_SERVICE_ACCOUNT` (the service account email). No secret is stored.

What is used: Search Console API (sitemaps, search analytics, URL Inspection — within
quotas). Not used: the Google Indexing API (only allowed for job postings/livestreams) and
no automation of the "Request indexing" button.

## Self-monitoring and self-repair

### Issue tracker (`scripts/seo/issue_tracker.py`, state in `seo-state/issues.json`)
Every problem found by the local audit, the live crawl, Google's URL Inspection, the content
report or Search Console performance becomes one tracked issue (`code|page`). Statuses:

| Status | Meaning |
|---|---|
| `open` | technical problem the automation may try to fix |
| `fix-proposed` | a repair pull request is open |
| `needs-approval` | content / ranking / canonical-consolidation problem — Claude only writes proposals, you decide |
| `needs-human` | 2 repair attempts failed, you closed the repair PR, or it came back after a fix |
| `technically-resolved` | our own checks no longer find it (the report says whether it is already **live on the site**) |
| `google-confirmed` | Google re-crawled the page **after** the fix went live and its inspection shows no problem |

"Technically resolved" and "Google confirmed" are always reported separately. A problem is
never marked resolved because a check was skipped (e.g. Search Console unavailable).

### What Claude may fix, and what merges automatically (`scripts/seo/autofix-policy.json`)
Claude prepares fixes for: noindex, robots.txt, sitemap entries, canonical, redirect loops /
chains / broken redirects, soft 404s, page-data / rendering problems, structured data,
duplicate or missing titles and descriptions, broken internal links, missing crawlable links.
It must find the root cause first and write it into the PR.

A fix **merges automatically only if all of these hold** (`scripts/seo/pr_risk.py`):
its category is in `auto_merge.categories` (titles/meta, broken links, sitemap, structured
data, page data, internal linking, noindex on pages that must be indexable); every SEO test
passes; the targeted issues are really gone; no file is deleted; no protected file is touched
(`.htaccess` redirects, `robots.txt`, policy pages, product/price data, tracking, workflows,
verification files, agents); no price, %, deposit, discount, tax, refund, wind or tracking
text changes; no canonical changes to another URL; no noindex is added; no major rewrite
(≤ 40 pages, ≤ 400 words, ≥ 80 % same words). Anything else is opened as a PR labelled
**needs-approval** and waits for you. Content problems (thin pages, near-duplicate location
pages, cannibalisation, declining pages, "crawled – not indexed", Google choosing another
canonical) only ever produce a proposals document (`docs/seo-proposals/…`) for approval.

To stop all automatic merging set `"auto_merge": {"enabled": false, …}`; to stop Claude
entirely set `"enabled": false`.

### Loop, alert and cost guards
- One Claude run per day (fixes) and one per week (proposals); one category per run; at most
  10 issues per run, 2 attempts per issue, 3-day cooldown; nothing new starts while a repair
  PR is open; `max_turns` 40 and `per_run_budget_usd` $8 per run, `monthly_budget_usd` $40.
- A problem that comes back after Claude fixed it goes to `needs-human` (never re-fixed in a loop).
- Proposals only run again when the set of items needing approval changes.
- Alerts (`seo-alert` issue) are sent once per distinct problem per week, not every day.
- Claude runs in a job whose GitHub token is **read-only**; it cannot push or merge. A second
  job applies its patch, runs the checks and opens the PR. No secret is printed or stored in reports.

### After a fix is merged
1. `seo-deploy-indexnow` waits until Hostinger serves the new build (`/nk-build.json`),
   verifies each changed page live, then notifies IndexNow (changed URLs only) and resubmits the
   sitemap to Google only if its URL list or a lastmod changed.
2. The fixed issues become "technically resolved — live on site"; their URLs are inspected right
   away and then daily until Google's last crawl is after the fix → "Google confirmed".

### Search Console data used
- **URL Inspection** — daily: pages fixed and awaiting Google, new or modified pages, pages with a
  problem, then a rotating sample (max 250/day); weekly: every sitemap URL, oldest result first,
  never more than Google's 2,000/day quota (paced under 600/min). History:
  `seo-state/inspections.json` (latest per URL) and `inspection-changes.jsonl` (what changed).
- **Search Analytics** — clicks, impressions, CTR, position, top queries/pages, declining pages,
  28 days vs previous 28; daily totals kept in `performance-history.json`.
- **Sitemaps** — status, errors, last read; submit only when the URL list / lastmods change.
- API calls per day are counted in `api-usage.json` and shown in the reports.

### Things Google offers no API for
**Validate Fix** and **Request Indexing** cannot be done through any official API, and the
automation does not click them. Each report lists the fixed pages with a direct
"inspect / request indexing" link, plus a link to the Page indexing report where you press
**Validate fix** (do it only once the item shows "live on site"). The Indexing API is not used.

### Reports
- Daily: the pinned GitHub issue **"SEO status (updated automatically)"** (label `seo-status`) is
  rewritten each morning (no email), and saved in `seo-state/reports/daily/`.
- Weekly: the same issue gets a comment (GitHub emails you) + `seo-state/reports/weekly/`, next to
  the existing full weekly report.
- Sections: Google index status, new problems, resolved problems, Claude repairs, awaiting
  Google re-crawl, waiting for you, search performance, sitemap, API usage & cost, manual actions.

## One-time setup: connect Claude (enables the automatic repairs)

Without this the tracker, reports and alerts still work; repairs are simply listed for you.

**Option A — Anthropic API key (pay per use, capped by the policy file)**
1. https://console.anthropic.com → *Settings → API keys → Create key* (name it `nkr-seo`).
   Optional but recommended: *Settings → Limits* → set a monthly spend limit (e.g. $40).
2. GitHub repository → *Settings → Secrets and variables → Actions → New repository secret*
   → Name `ANTHROPIC_API_KEY` → paste the key → *Add secret*.

**Option B — your Claude subscription**: on a computer with Claude Code installed run
`claude setup-token`, then add the token as secret `CLAUDE_CODE_OAUTH_TOKEN`.

**Required repository settings** (*Settings → Actions → General*):
- *Workflow permissions* → **Read and write permissions** and tick
  **Allow GitHub Actions to create and approve pull requests** → Save.
- Optional: *Settings → General → Pull Requests* → tick **Allow auto-merge** (used only if you
  turn on branch protection, so low-risk fixes merge after the required checks pass).

Test it: *Actions → SEO auto-repair (Claude Code) → Run workflow* (mode `fix`). If there is
nothing repairable it stops immediately at no cost.

## Bing

IndexNow needs no account setup. In Bing Webmaster Tools you can see submissions under
*IndexNow*. The sitemap is already listed in `robots.txt`.

## Recommended GitHub setting (stops regressions before they deploy)

Hostinger publishes `main` as soon as it changes. To make the SEO checks a hard gate,
work through pull requests and require the check: *Settings → Branches → Add rule* for
`main` → *Require status checks to pass* → select **validate** (from "SEO validate").
Even without this, the site builder refuses to finish when it finds a critical problem.

## Running locally

```
python3 scripts/generate_static_route_html.py          # build + sitemap + validation
python3 scripts/seo/validate_site.py                    # technical audit
python3 scripts/seo/content_report.py                   # duplicate / thin / orphans
python3 -m unittest discover -s scripts/seo/tests -v    # scenario + self-repair tests
python3 scripts/seo/issue_tracker.py summary --state seo-state        # issue counts (after state-branch.sh checkout)
python3 scripts/seo/pr_risk.py --base origin/main --category titles-meta  # would this change auto-merge?
node scripts/seo/render_check.mjs                       # browser check (needs playwright)
```
