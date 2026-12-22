# Technical SEO checks

Run `python3 site_checks.py robots robots.txt` to inspect directives, `python3 site_checks.py sitemap sitemap.xml` to inspect XML URLs, or `python3 site_checks.py links statuses.json` to classify recorded HTTP statuses. The JSON input for links is an object mapping URL strings to integer HTTP statuses. Only 404 and 410 are classified as broken; other HTTP errors are reported separately. These tools are offline and do not crawl links, fetch sitemaps, or implement full robots exclusion matching.

Run `python3 -m unittest discover -v` for all included tests.
