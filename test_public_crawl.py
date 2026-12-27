import unittest
from unittest.mock import patch
from public_crawl import discover

class CrawlTests(unittest.TestCase):
    def test_discovery_and_seo(self):
        base="https://example.org"
        html=b'<a href="/duplicate">dup</a><a href="/blocked">blocked</a><a href="/redirect">redirect</a><a href="/missing">missing</a><a href="/noindex">noindex</a><a href="https://else.example/">external</a><a href="/canonical">canon</a><img src="/photo.jpg"><video src="/clip.mp4"></video>'
        pages={
            "/robots.txt":(200,{},b"User-agent: *\nDisallow: /blocked"),
            "/":(200,{"Content-Type":"text/html"},html),
            "/duplicate":(200,{"Content-Type":"text/html"},html),
            "/redirect":(302,{"Location":"/destination"},b""),
            "/destination":(200,{"Content-Type":"text/html"},b"<h1>Destination</h1>"),
            "/missing":(404,{},b""),
            "/noindex":(200,{"Content-Type":"text/html","X-Robots-Tag":"noindex"},b"<h1>Hidden</h1>"),
            "/canonical":(200,{"Content-Type":"text/html"},b'<link rel="canonical" href="/">'),
        }
        calls=[]
        def fetch(url):
            calls.append(url)
            return pages[url.removeprefix(base)]
        progress=[]
        with patch("public_crawl.sleep"):
            result=discover(base+"/",progress=progress.append,fetch=fetch)
        rows={r["url"]:r for r in result["pages"]}
        self.assertEqual(rows[base+"/duplicate"]["duplicate_of"],base+"/")
        self.assertEqual(rows[base+"/blocked"]["reason"],"robots")
        self.assertNotIn(base+"/blocked",calls)
        self.assertEqual(rows[base+"/missing"]["status"],404)
        self.assertEqual(rows[base+"/redirect"]["location"],"/destination")
        self.assertIn(base+"/destination",result["urls"])
        self.assertNotIn(base+"/canonical",result["urls"])
        self.assertNotIn(base+"/noindex",result["urls"])
        self.assertEqual(rows[base+"/"]["images"],[base+"/photo.jpg"])
        self.assertEqual(rows[base+"/"]["videos"],[base+"/clip.mp4"])
        self.assertEqual(progress[-1]["scanned"],len(rows))
        self.assertTrue(all(u.startswith(base) for u in calls))
    def test_robots_fail_closed(self):
        with self.assertRaises(ValueError):
            discover("https://example.org/",fetch=lambda _: (503,{},b""))
    def test_bounded(self):
        with patch("public_crawl.sleep"):
            data=discover("https://example.org/",1,fetch=lambda u: (404,{},b"") if u.endswith("robots.txt") else (200,{"content-type":"text/html"},b'<a href="/next">Next</a>'))
        self.assertTrue(data["truncated"])
        self.assertEqual(len(data["pages"]),1)
