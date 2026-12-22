import unittest
from seo_audit import audit

class AuditTests(unittest.TestCase):
    def test_empty(self):
        self.assertFalse(audit("")["checks"]["title_present"])
    def test_title_and_description(self):
        result = audit('<title>A &amp; B</title><meta name="description" content="Example">')
        self.assertEqual(result["title"], "A & B")
        self.assertTrue(result["checks"]["description_present"])
    def test_images(self):
        result = audit('<img src="a"><img src="b" alt="">')
        self.assertEqual(result["images_without_alt_attribute"], 1)
    def test_canonical_and_schema(self):
        result = audit('<link rel="canonical" href="https://example.com"><script type="application/ld+json">{}</script>')
        self.assertTrue(result["checks"]["canonical_present"])
        self.assertEqual(result["json_ld_blocks"], 1)

if __name__ == "__main__":
    unittest.main()
