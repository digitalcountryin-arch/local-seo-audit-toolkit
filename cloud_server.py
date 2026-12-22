"""Cloud deployment bootstrap. No outbound URL fetching is enabled."""
import os
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

class Handler(BaseHTTPRequestHandler):
    def respond(self, head=False):
        path = urlsplit(self.path).path
        if path in ("/", "/health"):
            status, data = 200, {"service":"Digital Country Tools API","status":"ok","crawler":"disabled"}
        else:
            status, data = 404, {"error":"Not found"}
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        if not head:
            self.wfile.write(body)
    def do_GET(self):
        self.respond()
    def do_HEAD(self):
        self.respond(head=True)

if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0",int(os.environ.get("PORT","10000"))),Handler).serve_forever()
