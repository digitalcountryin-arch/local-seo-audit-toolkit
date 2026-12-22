import unittest
from schema_audit import inspect_schema

class SchemaTests(unittest.TestCase):
    def test_invalid_json(self):
        self.assertEqual(len(inspect_schema('<script type="application/ld+json">{bad}</script>')["syntax_errors"]), 1)
    def test_business(self):
        result = inspect_schema('<script type="application/ld+json">{"@graph":[{"@type":"LocalBusiness","name":"Example"}]}</script>')
        self.assertEqual(result["local_businesses"][0]["missing_fields"], ["address", "telephone", "url"])
    def test_empty(self):
        self.assertEqual(inspect_schema("")["blocks"], 0)
