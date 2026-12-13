# Nova Kingdom Rentals — SEO automation

Everything runs free in GitHub Actions. Hostinger hosting, the GitHub → Hostinger
deployment, DNS and the existing contact-form workflow are untouched.

## What happens automatically

| When | Workflow | What it does |
|---|---|---|
| You (or Claude) rebuild the site | `scripts/generate_static_route_html.py` | Rebuilds pages, updates the `llms.txt` catalogue, regenerates `sitemap.xml`, stamps each page with a content fingerprint, writes `/nk-build.json`, then **refuses to finish if there is a critical SEO problem**. |
| Pull request / push to `main` | `seo-validate.yml` | Scenario tests, sitemap up-to-date check, full technical validation (critical vs warning), duplicate/thin report, real-browser render check incl. slow and failed page data. |
| Push to `main` | `seo-deploy-indexnow.yml` | Waits until Hostinger has actually published the build, verifies each changed page live, then submits **only changed URLs** to IndexNow. Submits the sitemap to Search Console only if its URL list changed. |
| Daily 10:23 UTC | `seo-daily.yml` | Sampled live health check, retries pending IndexNow URLs, Search Console sitemap status + priority URL inspection. |
| Mondays 11:47 UTC | `seo-weekly.yml` | Full live crawl of every sitemap URL, technical + content audit, browser check, Search Console performance, weekly report. |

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
   permission **Full** (needed to submit the sitemap; *Restricted* is enough for reports only).
6. In GitHub: repository *Settings → Secrets and variables → Actions → New repository secret*
   - Name: `GSC_SERVICE_ACCOUNT_KEY`
   - Value: paste the **entire** contents of the JSON file → *Add secret*. Then delete the
     downloaded file from your computer.
7. Optional: *Variables* tab → `GSC_SITE` = `sc-domain:novakingdomrentals.com` (domain
   property) or `https://novakingdomrentals.com/` (URL-prefix property). If unset, the
   script finds whichever property the account can see.
8. Run *Actions → SEO daily health check → Run workflow* to confirm.

**Option B — keyless (Workload Identity Federation)**: create a workload identity pool +
GitHub provider for `booknovakingdom-ops/nova-kingdom-rentals-dist`, allow it to impersonate
the service account, then set repository *variables* `GCP_WORKLOAD_IDENTITY_PROVIDER`
(`projects/…/locations/global/workloadIdentityPools/…/providers/…`) and
`GCP_SERVICE_ACCOUNT` (the service account email). No secret is stored.

What is used: Search Console API (sitemaps, search analytics, URL Inspection — within
quotas). Not used: the Google Indexing API (only allowed for job postings/livestreams) and
no automation of the "Request indexing" button.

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
python3 -m unittest discover -s scripts/seo/tests -v    # scenario tests
node scripts/seo/render_check.mjs                       # browser check (needs playwright)
```
