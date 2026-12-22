"""Audit a public website from a trusted local command line."""
import argparse
import json
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.parse import urlsplit
from seo_audit import audit
from schema_audit import inspect_schema

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    args = parser.parse_args()
    parsed = urlsplit(args.url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password:
        parser.error("Supply an HTTP(S) URL without credentials")
    try:
        with build_opener(NoRedirect()).open(Request(args.url, headers={"User-Agent": "DigitalCountrySEOAudit/0.1"}), timeout=15) as response:
            if response.headers.get_content_type() != "text/html":
                parser.error("Expected an HTML response")
            raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                parser.error("HTML exceeds 2 MB")
            html = raw.decode(response.headers.get_content_charset() or "utf-8", errors="replace")
            report = audit(html)
            report["schema"] = inspect_schema(html)
            report["url"] = response.geturl()
            report["status"] = response.status
            checks = report["checks"]
            report["check_completion_percent"] = round(100 * sum(checks.values()) / len(checks))
            print(json.dumps(report, indent=2, ensure_ascii=False))
    except (OSError, ValueError, LookupError) as exc:
        parser.error(str(exc))

if __name__ == "__main__":
    main()
