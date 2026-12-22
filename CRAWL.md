 # Bounded link checks

Run `python3 crawl.py https://example.com --limit 10` only on a site you are authorized to inspect. Checks at most 20 same-origin links from one HTML page, waits at least one second between checks, and does not follow redirects. This is not a recursive crawler and does not automatically enforce robots.txt; check site policies first. Trusted local CLI only, never expose as a public service. Network behavior is not covered by the initial validation tests.
