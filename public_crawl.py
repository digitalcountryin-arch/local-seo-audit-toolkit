"""Bounded HTTPS crawl with explicit origin and robots policy."""
from collections import deque
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, urldefrag
from urllib.robotparser import RobotFileParser
from time import monotonic, sleep
from public_fetch import fetch_public, validate_url
from http.client import HTTPException
from hashlib import sha256

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links=[]
        self.images=[]
        self.videos=[]
        self.canonical=None
        self.noindex=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="a" and a.get("href"):
            self.links.append(a["href"])
        if tag=="img" and a.get("src"):
            self.images.append(a["src"])
        if tag in ("video","source") and a.get("src") and (tag=="video" or (a.get("type") or "").startswith("video/")):
            self.videos.append(a["src"])
        if tag=="link" and "canonical" in (a.get("rel") or "").lower().split():
            self.canonical=a.get("href")
        if tag=="meta" and (a.get("name") or "").lower() in ("robots","digitalcountrycrawler"):
            self.noindex |= "noindex" in (a.get("content") or "").lower().replace(","," ").split()

def discover(start,limit=20,progress=None,fetch=fetch_public):
    if type(limit) is not int or not 1<=limit<=30:
        raise ValueError("Limit must be 1-30")
    p=validate_url(start)
    origin="https://"+p.netloc
    def same(raw,base):
        try:
            u=urldefrag(urljoin(base,raw))[0]
            q=validate_url(u)
            return u if q.netloc==p.netloc else None
        except ValueError:
            return None
    status,_,body=fetch(origin+"/robots.txt")
    robots=RobotFileParser()
    if status==200:
        robots.parse(body.decode("utf-8","replace").splitlines())
    elif status in (404,410):
        robots.parse([])
    else:
        raise ValueError("Robots policy unavailable")
    delay=max(1,robots.crawl_delay("DigitalCountryCrawler") or 0)
    rate=robots.request_rate("DigitalCountryCrawler")
    if rate:
        delay=max(delay,rate.seconds/max(1,rate.requests))
    queue=deque([start])
    seen={start}
    rows=[]
    fingerprints={}
    deadline=monotonic()+45
    while queue and len(rows)<limit and monotonic()+delay<deadline:
        u=queue.popleft()
        row={"url":u,"included":False}
        if not robots.can_fetch("DigitalCountryCrawler",u):
            row["reason"]="robots"
        else:
            sleep(delay)
            try:
                status,headers,body=fetch(u)
                h={k.lower():v for k,v in headers.items()}
                row["status"]=status
                if 300<=status<400:
                    row.update(reason="redirect",location=h.get("location"))
                    target=same(h.get("location"),u) if h.get("location") else None
                    if target and target not in seen and len(seen)<limit*5:
                        seen.add(target)
                        queue.append(target)
                elif status!=200:
                    row["reason"]="http_error"
                elif "text/html" not in h.get("content-type","").lower():
                    row["reason"]="non_html"
                else:
                    page=Page()
                    page.feed(body.decode("utf-8","replace"))
                    canonical=same(page.canonical,u) if page.canonical else u
                    noindex=page.noindex or "noindex" in h.get("x-robots-tag","").lower()
                    row.update(canonical=canonical,noindex=noindex,included=not noindex and canonical==u,images=list(dict.fromkeys(filter(None,(same(x,u) for x in page.images))))[:100],videos=list(dict.fromkeys(filter(None,(same(x,u) for x in page.videos))))[:20])
                    digest=sha256(body).hexdigest()
                    if digest in fingerprints:
                        row["duplicate_of"]=fingerprints[digest]
                    else:
                        fingerprints[digest]=u
                    for link in page.links:
                        v=same(link,u)
                        if v and v not in seen and len(seen)<limit*5:
                            seen.add(v)
                            queue.append(v)
            except (OSError,ValueError,HTTPException):
                row["reason"]="fetch_error"
        rows.append(row)
        if progress:
            progress({"scanned":len(rows),"discovered":len(seen)})
    return {"pages":rows,"urls":[r["url"] for r in rows if r["included"]],"discovered":len(seen),"truncated":bool(queue)}
