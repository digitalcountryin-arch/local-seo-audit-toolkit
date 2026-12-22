import unittest
import threading
import http.client
import json
from unittest.mock import patch
from http.server import ThreadingHTTPServer
from sitemap_server import Handler, HOST, TOKEN

class ServerTests(unittest.TestCase):
    def setUp(self):
        self.server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
    def request(self,method,path,headers=None,body=None):
        c=http.client.HTTPConnection("127.0.0.1",self.server.server_port,timeout=5)
        try:
            c.request(method,path,body=body,headers=headers or {"Host":HOST})
            r=c.getresponse()
            return r.status,json.loads(r.read())
        finally:
            c.close()
    def test_session(self):
        self.assertEqual(self.request("GET","/api/session")[1]["token"],TOKEN)
    def test_wrong_host(self):
        self.assertEqual(self.request("GET","/api/session",{"Host":"evil.example"})[0],403)
    def test_no_token(self):
        self.assertEqual(self.request("POST","/api/crawl",{"Host":HOST})[0],403)
    def test_crawl(self):
        headers={"Host":HOST,"Origin":"http://"+HOST,"X-Local-Token":TOKEN,"Content-Type":"application/json"}
        with patch("sitemap_server.crawl",return_value=["https://example.com/"]) as crawler:
            status,data=self.request("POST","/api/crawl",headers,json.dumps({"url":"https://example.com/","limit":30}))
            self.assertEqual(status,200)
            self.assertEqual(data["urls"],["https://example.com/"])
            crawler.assert_called_once_with("https://example.com/",30)
        self.assertEqual(self.request("POST","/api/crawl",headers,json.dumps({"url":"https://example.com/","limit":101}))[0],400)
