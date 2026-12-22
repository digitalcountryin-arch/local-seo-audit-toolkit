# Website audit (experimental)

Python 3.10+; no third-party dependencies.

Run `python3 website_audit.py https://example.com` from your own terminal. Audit only websites you are authorized to inspect. This CLI makes a single HTML request (following redirects), with a 15-second socket timeout and 2 MB response limit. It is not designed for hosting as a public API: arbitrary URLs and redirects can reach private network resources.

The JSON report includes HTML checks, JSON-LD syntax errors, and a limited set of LocalBusiness field checks. The completion percentage measures only the included boolean checks, not search ranking or SEO quality. Schema checks are not full Schema.org or Google rich-result validation. JavaScript-rendered content, broken links, sitemap checks and search rankings are not covered.

Run `python3 -m unittest -v` to test offline checks. Live network behavior is not covered by these unit tests.
