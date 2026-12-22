"""Inspect JSON-LD syntax and local business fields in HTML."""
import json
from html.parser import HTMLParser

class Scripts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active = False
        self.blocks = []
    def handle_starttag(self, tag, attrs):
        if tag == "script" and (dict(attrs).get("type") or "").lower() == "application/ld+json":
            self.active = True
            self.blocks.append("")
    def handle_data(self, data):
        if self.active:
            self.blocks[-1] += data
    def handle_endtag(self, tag):
        if tag == "script":
            self.active = False

def inspect_schema(html):
    parser = Scripts()
    parser.feed(html)
    errors, businesses = [], []
    def visit(value):
        if isinstance(value, list):
            for item in value:
                visit(item)
        elif isinstance(value, dict):
            types = value.get("@type", [])
            if isinstance(types, str):
                types = [types]
            if isinstance(types, list) and any(t in ("LocalBusiness", "Restaurant", "Dentist", "HairSalon", "BeautySalon", "Store", "ProfessionalService") for t in types):
                businesses.append({"name": value.get("name"), "missing_fields": [k for k in ("name", "address", "telephone", "url") if not value.get(k)]})
            for item in value.values():
                visit(item)
    for index, block in enumerate(parser.blocks):
        try:
            visit(json.loads(block))
        except (ValueError, RecursionError) as exc:
            errors.append({"block": index + 1, "error": str(exc)})
    return {"blocks": len(parser.blocks), "syntax_errors": errors, "local_businesses": businesses}
