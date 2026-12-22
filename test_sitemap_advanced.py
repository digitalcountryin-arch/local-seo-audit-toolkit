import unittest
import xml.etree.ElementTree as ET
from sitemap_advanced import generate, NS, IMAGE, VIDEO
from sitemap_validate import validate

class AdvancedTests(unittest.TestCase):
    def test_index(self):
        raw=generate("index",["https://example.com/a.xml"])
        self.assertTrue(validate(raw)["valid"])
    def test_image(self):
        raw=generate("image",[{"loc":"https://example.com/","images":["https://cdn.example.com/a.jpg"]}])
        self.assertEqual(ET.fromstring(raw).find(".//{"+IMAGE+"}loc").text,"https://cdn.example.com/a.jpg")
    def test_video(self):
        video={"thumbnail_loc":"https://example.com/a.jpg","title":"A & B","description":"Demo","content_loc":"https://example.com/a.mp4"}
        raw=generate("video",[{"loc":"https://example.com/","videos":[video]}])
        self.assertEqual(ET.fromstring(raw).find(".//{"+VIDEO+"}title").text,"A & B")
        del video["content_loc"]
        with self.assertRaises(ValueError):
            generate("video",[{"loc":"https://example.com/","videos":[video]}])
    def test_invalid(self):
        for urls in (["javascript:alert(1)"],["https://a.example/","https://b.example/"],["https://user:pass@example.com/"]):
            with self.assertRaises(ValueError):
                generate("index",urls)
    def test_dtd(self):
        self.assertFalse(validate(b'<!DOCTYPE x [<!ENTITY a "bad">]><x>&a;</x>')["valid"])
