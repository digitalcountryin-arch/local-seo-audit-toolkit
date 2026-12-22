"""Generate XML from an authorized website using a trusted local CLI."""
import argparse
import time
from collections import deque
from html.parser import HTMLParser
from urllib.parse import urlsplit, urljoin, urldefrag
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError
from urllib.robotparser import RobotFileParser
import xml.etree.ElementTree as ET

AGENT = "DigitalCountrySitemap"
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.noindex = False
        self.canonical = None
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag == "meta" and (a.get("name") or "").lower() in ("robots", AGENT.lower()):
            self.noindex |= "noindex" in (a.get("content") or "").lower().replace(",", " ").split()
        if tag == "link" and "canonical" in (a.get("rel") or "").lower().split():
            self.canonical = a.get("href")

def origin(url):
    p = urlsplit(url)
    if p.scheme not in ("http", "https") or not p.hostname or p.username or p.password:
        raise ValueError("Expected HTTP(S) URL without credentials")
    return p.scheme, p.hostname, p.port or (443 if p.scheme == "https" else 80)

def xml_sitemap(urls):
    root = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for url in sorted(set(urls)):
        ET.SubElement(ET.SubElement(root, "url"), "loc").text = url
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)

def crawl(start, limit=30):
    base = origin(start)
    if not 1 <= limit <= 100:
        raise ValueError("Limit must be 1-100")
    opener = build_opener(NoRedirect())
    def fetch(url):
        with opener.open(Request(url, headers={"User-Agent": AGENT}), timeout=10) as r:
            raw = r.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError("Response too large")
            return raw.decode(r.headers.get_content_charset() or "utf-8", errors="replace"), r.headers
    robots = RobotFileParser()
    try:
        body, _ = fetch(urljoin(start, "/robots.txt"))
        robots.parse(body.splitlines())
    except HTTPError as e:
        code = e.code
        e.close()
        if code not in (404, 410):
            raise
        robots.parse([])
    delay = max(1, robots.crawl_delay(AGENT) or 0, robots.crawl_delay("*") or 0)
    for group in (AGENT, "*"):
        rate = robots.request_rate(group)
        if rate and rate.requests > 0:
            delay = max(delay, rate.seconds / rate.requests)
    queue = deque([urldefrag(start)[0]])
    seen, included = set(), []
    while queue and len(seen) < limit:
        url = queue.popleft()
        if url in seen:
            continue
        seen.add(url)
        if not robots.can_fetch(AGENT, url):
            continue
        time.sleep(delay)
        try:
            body, headers = fetch(url)
            if headers.get_content_type() != "text/html":
                continue
            page = Page()
            page.feed(body)
            canonical = urldefrag(urljoin(url, page.canonical))[0] if page.canonical else url
            if not page.noindex and "noindex" not in headers.get("X-Robots-Tag", "").lower() and canonical == url:
                included.append(url)
            for link in page.links:
                target = urldefrag(urljoin(url, link))[0]
                try:
                    if origin(target) == base and target not in seen and target not in queue and len(queue) < limit * 5:
                        queue.append(target)
                except ValueError:
                    continue
        except (OSError, ValueError, LookupError):
            continue
    return included

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("url")
    p.add_argument("--limit", type=int, default=30)
    p.add_argument("--output", default="sitemap.xml")
    a = p.parse_args()
    urls = crawl(a.url, a.limit)
    with open(a.output, "wb") as f:
        f.write(xml_sitemap(urls))
    print(f"Exported {len(urls)} URLs")
