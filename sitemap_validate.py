"""Offline structural checks; does not fetch or verify indexability."""
import argparse
import json
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit
from pathlib import Path

NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
def validate(raw):
    errors = []
    if len(raw) > 52428800:
        return {"valid": False, "errors": ["File exceeds 50 MiB"]}
    if b"\x00" in raw or b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        return {"valid": False, "errors": ["Only UTF-8 XML without DTD or entities is supported"]}
    try:
        root = ET.fromstring(raw.decode("utf-8-sig"))
    except (ET.ParseError, UnicodeError) as exc:
        return {"valid": False, "errors": [str(exc)]}
    kinds = {NS+"urlset": NS+"url", NS+"sitemapindex": NS+"sitemap"}
    if root.tag not in kinds:
        return {"valid": False, "errors": ["Unsupported root or namespace"]}
    entries = list(root)
    if not 1 <= len(entries) <= 50000:
        errors.append("Expected 1 to 50,000 entries")
    seen, origins = set(), set()
    for i, entry in enumerate(entries, 1):
        locs = entry.findall(NS+"loc")
        if entry.tag != kinds[root.tag] or len(locs) != 1:
            errors.append(f"Entry {i}: expected one loc")
            continue
        loc = locs[0].text or ""
        try:
            p = urlsplit(loc)
            if p.scheme not in ("http", "https") or not p.hostname or p.username or p.password or p.fragment or len(loc) >= 2048 or any(c.isspace() for c in loc):
                raise ValueError()
            origins.add((p.scheme, p.hostname, p.port or (443 if p.scheme == "https" else 80)))
        except ValueError:
            errors.append(f"Entry {i}: invalid URL")
        if loc in seen:
            errors.append(f"Entry {i}: duplicate URL")
        seen.add(loc)
    if len(origins) > 1:
        errors.append("Mixed origins are not supported by this validator")
    return {"valid": not errors, "kind": root.tag.removeprefix(NS), "entries": len(entries), "errors": errors}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file")
    args = parser.parse_args()
    with Path(args.file).open("rb") as f:
        report = validate(f.read(52428801))
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["valid"] else 1)
