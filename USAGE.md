# Local SEO Audit Toolkit — initial prototype

A dependency-free Python 3 command-line tool for inspecting local HTML files. Run `python3 seo_audit.py page.html` to produce a JSON report. Run `python3 -m unittest -v` to execute the included tests.

Current checks: title, meta description, H1 count, image alt attribute presence, canonical links, viewport and JSON-LD block count.

Limitations: this is a static HTML inspection tool, not a ranking predictor. It does not fetch URLs, execute JavaScript, validate schema contents, check broken links, or measure local search rankings. Empty alt attributes may be appropriate for decorative images. No data is transmitted.

Contributions: submit an issue or pull request with a reproducible example and tests. Do not include private client data.
