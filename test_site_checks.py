import unittest
from site_checks import robots_report, sitemap_report, link_report

class SiteChecksTests(unittest.TestCase):
    def test_robots(self):
        report = robots_report("User-agent: *\nDisallow: /private\nSitemap: https://example.com/sitemap.xml")
        self.assertEqual(report["groups"][0]["rules"][0]["path"], "/private")
        self.assertEqual(len(report["sitemaps"]), 1)
    def test_sitemap(self):
        report = sitemap_report('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://example.com/</loc></url></urlset>')
        self.assertEqual(report["count"], 1)
        self.assertEqual(report["invalid_urls"], [])
    def test_invalid_xml(self):
        self.assertIn("error", sitemap_report("<urlset>"))
    def test_links(self):
        self.assertEqual(link_report({"a":404,"b":403,"c":200})["broken"], ["a"])
