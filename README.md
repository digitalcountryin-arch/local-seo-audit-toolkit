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
