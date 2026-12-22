"""Extract same-origin HTTP links from local HTML without crawling."""
import argparse
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urldefrag

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs=[]
    def handle_starttag(self,tag,attrs):
        if tag=="a":
            href=dict(attrs).get("href")
            if href:
                self.hrefs.append(href)

def extract(html,base):
    p=Links()
    p.feed(html)
    origin=urlsplit(base)
    result=set()
    for href in p.hrefs:
        try:
            url=urldefrag(urljoin(base,href))[0]
            parts=urlsplit(url)
            if parts.scheme in ("http","https") and parts.scheme==origin.scheme and parts.netloc==origin.netloc and not parts.username and not parts.password:
                result.add(url)
        except ValueError:
            continue
    return sorted(result)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file",type=Path)
    parser.add_argument("base")
    args=parser.parse_args()
    print(json.dumps(extract(args.file.read_text(encoding="utf-8"),args.base),indent=2))
