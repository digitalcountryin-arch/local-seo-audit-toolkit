"""Offline HTML SEO audit. No network requests or external dependencies."""
import argparse
import json
from html.parser import HTMLParser
from pathlib import Path

class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = []
        self.in_title = False
        self.meta = {}
        self.headings = []
        self.images = 0
        self.missing_alt = 0
        self.canonical = []
        self.schema = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self.in_title = True
        elif tag == "meta" and a.get("name"):
            self.meta[a["name"].lower()] = a.get("content") or ""
        elif tag == "h1":
            self.headings.append(tag)
        elif tag == "img":
            self.images += 1
            self.missing_alt += int("alt" not in a)
        elif tag == "link" and "canonical" in (a.get("rel") or "").lower().split():
            self.canonical.append(a.get("href"))
        elif tag == "script" and (a.get("type") or "").lower() == "application/ld+json":
            self.schema += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title.append(data)

def audit(html):
    page = Page()
    page.feed(html)
    page.close()
    title = "".join(page.title).strip()
    description = page.meta.get("description", "").strip()
    return {"title": title, "title_length": len(title),
            "description": description, "description_length": len(description),
            "h1_count": len(page.headings), "images": page.images,
            "images_without_alt_attribute": page.missing_alt,
            "canonical_urls": page.canonical, "json_ld_blocks": page.schema,
            "checks": {"title_present": bool(title),
                       "description_present": bool(description),
                       "h1_present": bool(page.headings),
                       "all_images_have_alt_attribute": page.missing_alt == 0,
                       "canonical_present": any(page.canonical),
                       "viewport_present": bool(page.meta.get("viewport"))}}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="Local UTF-8 HTML file")
    args = parser.parse_args()
    try:
        print(json.dumps(audit(args.file.read_text(encoding="utf-8")), indent=2, ensure_ascii=False))
    except (OSError, UnicodeError) as exc:
        parser.error(str(exc))

if __name__ == "__main__":
    main()
