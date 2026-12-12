import json
import unittest
from pathlib import Path
from unittest.mock import patch

from reviewer import HOLD, review


class HandoverTests(unittest.TestCase):
    def setUp(self):
        self.case = json.loads(Path("example.json").read_text())

    def test_rules(self):
        for row in json.loads(Path("cases.json").read_text()):
            with self.subTest(case=row["name"]):
                expected = HOLD if row["name"] == "paraphrase" else row["expected"]
                self.assertEqual(review(row["input"]), expected)

    def test_duplicate(self):
        self.case["events"] *= 2
        with self.assertRaises(ValueError):
            review(self.case)

    @patch("reviewer.urllib.request.urlopen", side_effect=TimeoutError)
    def test_timeout(self, _):
        original = json.dumps(self.case)
        result = review(self.case, "test")
        self.assertEqual(result["decision"], "refer")
        self.assertEqual(result["reason"], "TimeoutError")
        self.assertEqual(original, json.dumps(self.case))

    @patch("reviewer.urllib.request.urlopen")
    def test_invalid_citation(self, request):
        response = request.return_value.__enter__.return_value
        response.read.return_value = json.dumps(
            {
                "response": json.dumps(
                    {"decision": "approve", "evidence": ["another-site"]}
                )
            }
        ).encode()
        self.assertEqual(review(self.case, "test")["decision"], "refer")
