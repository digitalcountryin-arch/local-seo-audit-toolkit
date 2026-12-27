"""Opt-in, token-gated cloud crawler. Never expose the trusted local crawler."""
import json
import os
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from time import monotonic
from urllib.parse import urlsplit
from public_crawl import discover
from public_fetch import validate_url

ROOT = Path(__file__).resolve().parent
FILES = {name: kind for name,kind in [
    ("index.html","text/html"), ("sitemap.html","text/html"),
    ("sitemap.mjs","text/javascript"), ("sitemap-auto.mjs","text/javascript"),
    ("sitemap-media.mjs","text/javascript")]}
PAGES_ORIGIN = "https://digitalcountryin-arch.github.io"

class Jobs:
    def __init__(self, crawl=discover, cooldown=15):
        self.crawl = crawl
        self.cooldown = cooldown
        self.lock = threading.Lock()
        self.jobs = {}
        self.last = -float("inf")
        self.active = False

    def start(self, url, limit):
        validate_url(url)
        if type(limit) is not int or not 1 <= limit <= 30:
            raise ValueError("Limit must be 1–30")
        with self.lock:
            now = monotonic()
            self.jobs = {k:v for k,v in self.jobs.items() if now-v["created"]<600}
            if self.active or now-self.last < self.cooldown or len(self.jobs)>=10:
                return None
            job = secrets.token_urlsafe(24)
            self.jobs[job] = {"created":now,"status":"running","scanned":0,"discovered":1}
            self.active = True
            self.last = now
        def update(progress):
            with self.lock:
                self.jobs[job].update(progress)
        def work():
            try:
                result = self.crawl(url,limit,progress=update)
                update({"status":"complete","result":result})
            except Exception:
                update({"status":"failed","error":"Crawl failed. Check public HTTPS, robots policy and connectivity."})
            finally:
                with self.lock:
                    self.active = False
                    self.last = monotonic()
        threading.Thread(target=work,daemon=True).start()
        return job

    def read(self, job):
        with self.lock:
            row = self.jobs.get(job)
            if not row or monotonic()-row["created"]>=600:
                return None
            return {k:v for k,v in row.items() if k!="created"}

class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def origin_ok(self):
        return self.headers.get("Origin") in self.server.allowed_origins

    def authorized(self):
        token = self.server.token
        return bool(token and (self.origin_ok() or self.headers.get("Origin") is None) and secrets.compare_digest(
            self.headers.get("Authorization","").encode(),("Bearer "+token).encode()))

    def send_data(self, status, data, kind="application/json", head=False):
        body = json.dumps(data).encode() if kind=="application/json" else data
        self.send_response(status)
        self.send_header("Content-Type",kind+"; charset=utf-8")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        if self.origin_ok():
            self.send_header("Access-Control-Allow-Origin",self.headers["Origin"])
            self.send_header("Vary","Origin")
        self.end_headers()
        if not head:
            self.wfile.write(body)

    def do_OPTIONS(self):
        if not self.origin_ok():
            return self.send_data(403,{"error":"Origin not allowed"})
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin",self.headers["Origin"])
        self.send_header("Vary","Origin")
        self.send_header("Access-Control-Allow-Methods","GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers","Authorization, Content-Type")
        self.send_header("Content-Length","0")
        self.end_headers()

    def do_GET(self):
        self.get(False)

    def do_HEAD(self):
        self.get(True)

    def get(self, head):
        path=urlsplit(self.path).path
        if path in ("/","/health","/api/config"):
            return self.send_data(200,{"service":"Digital Country Tools API","status":"ok",
                "crawler":"enabled" if self.server.token else "disabled"},head=head)
        if path.startswith("/api/jobs/"):
            if not self.authorized():
                return self.send_data(403,{"error":"Authorization required"},head=head)
            row=self.server.jobs.read(path.removeprefix("/api/jobs/"))
            return self.send_data(200 if row else 404,row or {"error":"Job not found"},head=head)
        name=path.lstrip("/")
        if name in FILES:
            return self.send_data(200,(ROOT/name).read_bytes(),FILES[name],head)
        self.send_data(404,{"error":"Not found"},head=head)

    def do_POST(self):
        if self.path!="/api/crawl":
            return self.send_data(404,{"error":"Not found"})
        if not self.authorized():
            return self.send_data(403,{"error":"Authorization required or crawler disabled"})
        try:
            if self.headers.get("Transfer-Encoding") or self.headers.get_content_type()!="application/json":
                raise ValueError()
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=8192:
                raise ValueError()
            data=json.loads(self.rfile.read(size))
            if not isinstance(data,dict):
                raise ValueError()
            job=self.server.jobs.start(data["url"],data.get("limit",30))
        except (ValueError,KeyError,TypeError,OSError):
            return self.send_data(400,{"error":"Invalid public HTTPS request or limit (1–30)"})
        if not job:
            return self.send_data(429,{"error":"Crawler busy or cooling down; try again later"})
        self.send_data(202,{"job":job})

class Server(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,address,token="",origin="",jobs=None):
        super().__init__(address,Handler)
        self.token=token if len(token)>=32 else ""
        self.allowed_origins={PAGES_ORIGIN}
        if origin:
            self.allowed_origins.add(origin)
        self.jobs=jobs or Jobs()
        self.slots=threading.BoundedSemaphore(16)

    def process_request(self,request,client_address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request,client_address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self,request,client_address):
        try:
            super().process_request_thread(request,client_address)
        finally:
            self.slots.release()

if __name__=="__main__":
    Server(("0.0.0.0",int(os.environ.get("PORT","10000"))),
           os.environ.get("CRAWLER_TOKEN",""),os.environ.get("CRAWLER_ORIGIN","")).serve_forever()
