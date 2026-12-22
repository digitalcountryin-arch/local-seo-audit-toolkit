import unittest
from crawl import crawl
class CrawlTests(unittest.TestCase):
    def test_invalid_url(self):
        with self.assertRaises(ValueError):
            crawl("file:///tmp/a")
    def test_limit(self):
        with self.assertRaises(ValueError):
            crawl("https://example.com",limit=21)
