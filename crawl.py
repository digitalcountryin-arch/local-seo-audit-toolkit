"""Bounded same-origin link checks for authorized sites, local CLI only."""
import argparse
import json
import time
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError
from extract_links import extract

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def crawl(url, limit=10, delay=1.0):
    p=urlsplit(url)
    if p.scheme not in ("http","https") or not p.hostname or p.username or p.password:
        raise ValueError("Expected HTTP(S) URL without credentials")
    if not 1<=limit<=20 or delay<1:
        raise ValueError("Limit must be 1-20 and delay at least one second")
    opener=build_opener(NoRedirect())
    def request(target):
        return opener.open(Request(target,headers={"User-Agent":"DigitalCountrySEOAudit/0.2"}),timeout=10)
    with request(url) as response:
        if response.headers.get_content_type()!="text/html":
            raise ValueError("Expected HTML")
        raw=response.read(2_000_001)
        if len(raw)>2_000_000:
            raise ValueError("HTML too large")
        html=raw.decode(response.headers.get_content_charset() or "utf-8",errors="replace")
    results=[]
    for link in extract(html,url)[:limit]:
        time.sleep(delay)
        try:
            with request(link) as response:
                results.append({"url":link,"status":response.status})
        except HTTPError as exc:
            results.append({"url":link,"status":exc.code})
            exc.close()
        except OSError as exc:
            results.append({"url":link,"error":str(exc)})
    return results

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--limit",type=int,default=10)
    args=parser.parse_args()
    print(json.dumps(crawl(args.url,args.limit),indent=2))
