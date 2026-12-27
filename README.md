# Local SEO Audit Toolkit

[![Python tests](https://github.com/digitalcountryin-arch/local-seo-audit-toolkit/actions/workflows/tests.yml/badge.svg)](https://github.com/digitalcountryin-arch/local-seo-audit-toolkit/actions/workflows/tests.yml)

An experimental, dependency-free Python toolkit by Digital Country for developers and agencies inspecting authorized websites.

## Quick start

Requires Python 3.10 or newer. Clone this repository and run from its root:

```sh
python3 seo_audit.py page.html
python3 website_audit.py https://example.com
python3 site_checks.py robots robots.txt
python3 site_checks.py sitemap sitemap.xml
python3 site_checks.py links statuses.json
python3 -m unittest discover -v
```

The link status file is a JSON object mapping URLs to HTTP status integers. Reports are JSON. HTML checks cover titles, descriptions, headings, alt attributes, canonical URLs and viewport. Live HTML analysis also inspects JSON-LD syntax and selected local business fields.

## Limitations

This is a preview, not a production crawler or search ranking predictor. Sitemap, robots and link status checks use local input files. No JavaScript rendering, full schema validation or interactive dashboard is provided. The live CLI must not be exposed to untrusted users as a web service. See SECURITY.md.

## Contributing

See CONTRIBUTING.md, USAGE.md, WEBSITE_AUDIT.md and SITE_CHECKS.md. Contributions and reproducible bug reports are welcome. See LICENSE for licensing terms.

## Bounded link checking

Run `python3 crawl.py https://example.com --limit 10` for authorized sites. See CRAWL.md. This checks links from one page, not a recursive crawl.


## Advanced sitemap utilities

Browser generator: [XML, HTML and CSV](https://digitalcountryin-arch.github.io/local-seo-audit-toolkit/sitemap.html).

Python 3.10+ local CLI:

```sh
python3 sitemap_crawl.py https://example.com --limit 30
python3 sitemap_validate.py sitemap.xml
python3 sitemap_advanced.py index index.json sitemap-index.xml
python3 sitemap_advanced.py image images.json sitemap-images.xml
python3 sitemap_advanced.py video videos.json sitemap-videos.xml
python3 -m unittest discover -v
```

Example index.json: `["https://example.com/sitemap.xml"]`.

Example images.json: `[{"loc":"https://example.com/","images":["https://example.com/photo.jpg"]}]`.

Example videos.json: `[{"loc":"https://example.com/","videos":[{"thumbnail_loc":"https://example.com/thumb.jpg","title":"Demo","description":"Example video","content_loc":"https://example.com/video.mp4"}]}]`.

Advanced generators use supplied metadata, not automatic media discovery. Validator performs basic structural checks, not full XSD validation or search-engine eligibility checks. The crawler is for authorized trusted local use only; it is not SSRF hardened, does not render JavaScript, and uses Python robotparser with limited robots syntax support. Never expose it as a public URL-fetching API. No paid API is needed.

## Cloud crawler (operator preview, disabled by default)

The cloud service uses the separate public HTTPS transport, not the trusted
local crawler. It checks resolved IPs, pins the connection to a public address,
rejects credentials/nonstandard ports, does not follow redirects at the
transport layer, checks robots policy and bounds response size and discovery.
Same-origin redirect destinations are queued separately and checked again.
Reports include HTTP status, redirect destination, canonical, noindex,
exact-body duplicates, and same-origin image/video URLs. No JS rendering;
media metadata and canonical/duplicate interpretation require human review.

For local review of the cloud UI, run the server with an origin matching the
browser and a random 32+ character token, e.g. in a shell:

```sh
export CRAWLER_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
export CRAWLER_ORIGIN=http://127.0.0.1:10000
python cloud_server.py
```

Open http://127.0.0.1:10000/sitemap.html (use the token from your environment).
On Render, set CRAWLER_TOKEN as a secret and CRAWLER_ORIGIN to the verified
HTTPS service origin. Do not commit the token. The GitHub Pages frontend uses
the crawler-api meta tag in sitemap.html; verify the service hostname before
activation. The default suggested hostname is derived from render.yaml and
has not been independently verified. Manual exports continue working without
the cloud API. The operator supplies the token per crawl; it is never saved.

API: GET /api/config reports availability; POST /api/crawl accepts JSON url
and limit (1–30), returns a job ID; GET /api/jobs/{id} reports progress/result.
Authenticated calls require Authorization: Bearer TOKEN. Only configured origins
receive CORS authorization. One job at a time, 15-second cooldown after a job,
up to ten retained jobs with ten-minute expiry, 16 HTTP worker slots. Restart
loses jobs. Run one process only. Reverse proxy and network egress restrictions
are recommended before production; the time budget is best-effort (DNS and
socket operations may delay it). Do not expose an anonymous public crawler.
Use the report to export discovered URLs and images; video links require verified
thumbnail/title/description metadata, and sitemap index requires real sitemap URLs.
