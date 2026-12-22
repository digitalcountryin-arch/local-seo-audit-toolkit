"""Trusted local desktop use only. Never expose this server to the internet."""
import json
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from sitemap_crawl import crawl

ROOT = Path(__file__).resolve().parent
TOKEN = secrets.token_urlsafe(32)
LOCK = threading.Lock()
HOST = "127.0.0.1:8765"
FILES = {"sitemap.html":"text/html", "sitemap.mjs":"text/javascript", "sitemap-media.mjs":"text/javascript", "sitemap-auto.mjs":"text/javascript", "index.html":"text/html"}

class Handler(BaseHTTPRequestHandler):
    def send_data(self, status, data, kind):
        self.send_response(status)
        self.send_header("Content-Type", kind+"; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)
    def reply(self, status, data):
        self.send_data(status,json.dumps(data).encode(),"application/json")
    def valid_host(self):
        return self.headers.get("Host")==HOST
    def do_GET(self):
        if not self.valid_host():
            return self.reply(403,{"error":"Invalid host"})
        path=urlsplit(self.path).path
        if path=="/api/session":
            return self.reply(200,{"token":TOKEN})
        name=path.lstrip("/") or "sitemap.html"
        if name not in FILES:
            return self.reply(404,{"error":"Not found"})
        self.send_data(200,(ROOT/name).read_bytes(),FILES[name])
    def do_POST(self):
        if not self.valid_host() or self.headers.get("Origin")!="http://"+HOST or not secrets.compare_digest(self.headers.get("X-Local-Token",""),TOKEN):
            return self.reply(403,{"error":"Local session required"})
        if self.path!="/api/crawl":
            return self.reply(404,{"error":"Not found"})
        if not LOCK.acquire(blocking=False):
            return self.reply(429,{"error":"A crawl is already running"})
        try:
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=8192:
                raise ValueError("Invalid request size")
            data=json.loads(self.rfile.read(size))
            limit=data.get("limit",30)
            if type(limit) is not int or not 1<=limit<=100:
                raise ValueError("Limit must be 1-100")
            urls=crawl(data["url"],limit)
            self.reply(200,{"urls":urls})
        except (ValueError,KeyError,TypeError,OSError):
            self.reply(400,{"error":"Crawl failed. Check URL, robots restrictions and connectivity."})
        finally:
            LOCK.release()

if __name__=="__main__":
    print("Open http://"+HOST+"/sitemap.html — trusted local use only")
    ThreadingHTTPServer(("127.0.0.1",8765),Handler).serve_forever()
