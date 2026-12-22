import unittest
from unittest.mock import patch
from email.message import Message
from sitemap_crawl import crawl, xml_sitemap, origin

class Response:
    def __init__(self, body, kind):
        self.body = body.encode()
        self.headers = Message()
        self.headers['Content-Type'] = kind
    def read(self, size):
        return self.body[:size]
    def __enter__(self):
        return self
    def __exit__(self, *args):
        pass

class CrawlerTests(unittest.TestCase):
    def test_filters(self):
        base = 'https://example.com'
        pages = {
            base+'/robots.txt': ('User-agent: *\nDisallow: /private', 'text/plain'),
            base+'/': ('<a href="/private">private</a><a href="/ok">ok</a><a href="/hidden">hidden</a><a href="/duplicate">duplicate</a><a href="https://other.example/">external</a>', 'text/html'),
            base+'/ok': ('<title>OK</title>', 'text/html'),
            base+'/hidden': ('<meta name="robots" content="noindex, follow">', 'text/html'),
            base+'/duplicate': ('<link rel="canonical" href="/ok">', 'text/html'),
        }
        with patch('sitemap_crawl.build_opener') as opener, patch('sitemap_crawl.time.sleep'):
            opener.return_value.open.side_effect = lambda request, **kw: Response(*pages[request.full_url])
            self.assertEqual(crawl(base+'/'), [base+'/', base+'/ok'])
            visited = [c.args[0].full_url for c in opener.return_value.open.call_args_list]
            self.assertNotIn(base+'/private', visited)
    def test_xml(self):
        self.assertIn(b'&amp;', xml_sitemap(['https://example.com/?a=1&b=2']))
    def test_invalid_origin(self):
        for url in ('file:///tmp/a', 'https://user:pass@example.com/'):
            with self.assertRaises(ValueError):
                origin(url)
