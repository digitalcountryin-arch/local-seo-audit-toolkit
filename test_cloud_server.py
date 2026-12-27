import json
import threading
import time
import unittest
from http.client import HTTPConnection
from cloud_server import Server, Jobs, PAGES_ORIGIN

TOKEN = "test-only-token-" + "a"*32

class CloudTests(unittest.TestCase):
    def setUp(self):
        self.release=threading.Event()
        def crawl(url,limit,progress):
            progress({"scanned":1,"discovered":2})
            self.release.wait(3)
            return {"urls":[url],"pages":[],"discovered":2,"truncated":False}
        self.server=Server(("127.0.0.1",0), TOKEN, jobs=Jobs(crawl,cooldown=15))
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
    def tearDown(self):
        self.release.set()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
    def request(self,method,path,body=None,origin=PAGES_ORIGIN,token=TOKEN):
        h={"Content-Type":"application/json"}
        if origin is not None:h["Origin"]=origin
        if token:h["Authorization"]="Bearer "+token
        c=HTTPConnection("127.0.0.1",self.server.server_port,timeout=3)
        try:
            c.request(method,path,body=json.dumps(body) if body is not None else None,headers=h)
            r=c.getresponse()
            raw=r.read()
            return r.status,dict(r.getheaders()),json.loads(raw) if raw else None
        finally:c.close()
    def test_disabled_and_auth(self):
        self.server.token=""
        self.assertEqual(self.request("GET","/api/config")[2]["crawler"],"disabled")
        self.assertEqual(self.request("POST","/api/crawl",{"url":"https://example.org"})[0],403)
    def test_denied_origin_and_token(self):
        for origin,token in [("https://untrusted.example",TOKEN),(PAGES_ORIGIN,"bad"),(PAGES_ORIGIN,"")]:
            status,headers,_=self.request("POST","/api/crawl",{"url":"https://example.org"},origin,token)
            self.assertEqual(status,403)
            if origin!=PAGES_ORIGIN:self.assertNotIn("Access-Control-Allow-Origin",headers)
    def test_preflight(self):
        status,headers,_=self.request("OPTIONS","/api/crawl")
        self.assertEqual(status,204)
        self.assertEqual(headers["Access-Control-Allow-Origin"],PAGES_ORIGIN)
        self.assertEqual(self.request("OPTIONS","/api/crawl",origin="https://evil.example")[0],403)
    def test_invalid_requests(self):
        for payload in ([],{},{"url":"http://example.org"},{"url":"https://user@example.org"},
                        {"url":"https://example.org","limit":True},{"url":"https://example.org","limit":31}):
            self.assertEqual(self.request("POST","/api/crawl",payload)[0],400)
    def test_job_progress_busy_completion_and_cooldown(self):
        payload={"url":"https://example.org/","limit":3}
        status,_,data=self.request("POST","/api/crawl",payload)
        self.assertEqual(status,202)
        path="/api/jobs/"+data["job"]
        for _ in range(30):
            state=self.request("GET",path)[2]
            if state["scanned"]==1:break
            time.sleep(.01)
        self.assertEqual(state["scanned"],1)
        self.assertEqual(self.request("GET",path,token="")[0],403)
        self.assertEqual(self.request("POST","/api/crawl",payload)[0],429)
        self.release.set()
        for _ in range(30):
            state=self.request("GET",path,origin=None)[2]
            if state["status"]=="complete":break
            time.sleep(.01)
        self.assertEqual(state["result"]["urls"],[payload["url"]])
        self.assertEqual(self.request("POST","/api/crawl",payload)[0],429)
        self.assertEqual(self.request("GET","/api/jobs/unknown")[0],404)
    def test_static_allowlist(self):
        self.assertEqual(self.request("GET","/cloud_server.py")[0],404)
