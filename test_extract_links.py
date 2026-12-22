import unittest
from extract_links import extract
class LinkTests(unittest.TestCase):
    def test_same_origin(self):
        self.assertEqual(extract('<a href="/a#x">a</a><a href="/a">b</a><a href="https://other.test">c</a>',"https://example.com"),["https://example.com/a"])
