"""Offline checks for robots.txt, sitemap XML and recorded link statuses."""
import argparse
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit

def robots_report(text):
    groups, sitemaps = [], []
    group = None
    for line in text.splitlines():
        key, sep, value = line.split("#", 1)[0].partition(":")
        if not sep:
            continue
        key, value = key.strip().lower(), value.strip()
        if key == "sitemap":
            sitemaps.append(value)
        elif key == "user-agent":
            if group is None or group["rules"]:
                group = {"agents": [], "rules": []}
                groups.append(group)
            group["agents"].append(value)
        elif key in ("allow", "disallow") and group is not None:
            group["rules"].append({"directive": key, "path": value})
    return {"groups": groups, "sitemaps": sitemaps}

def sitemap_report(text):
    if "<!DOCTYPE" in text.upper() or "<!ENTITY" in text.upper():
        return {"error": "DTD and entities are not supported"}
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        return {"error": str(exc)}
    kind = root.tag.split("}")[-1]
    if kind not in ("urlset", "sitemapindex"):
        return {"error": "Unexpected sitemap root"}
    urls = [(node.text or "").strip() for node in root.findall(".//{*}loc")]
    def valid(url):
        try:
            p = urlsplit(url)
            return p.scheme in ("http", "https") and bool(p.hostname)
        except ValueError:
            return False
    return {"type": kind, "count": len(urls), "invalid_urls": [u for u in urls if not valid(u)], "duplicate_count": len(urls)-len(set(urls))}

def link_report(statuses):
    return {"broken": [url for url, status in statuses.items() if status in (404, 410)],
            "other_http_errors": [url for url, status in statuses.items() if isinstance(status, int) and status >= 400 and status not in (404, 410)]}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=["robots", "sitemap", "links"])
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    text = args.file.read_text(encoding="utf-8")
    result = robots_report(text) if args.kind == "robots" else sitemap_report(text) if args.kind == "sitemap" else link_report(json.loads(text))
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
