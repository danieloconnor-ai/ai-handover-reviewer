import json
import unittest
from pathlib import Path
from unittest.mock import patch

from reviewer import assess, referral, review
from score import score


class HandoverTests(unittest.TestCase):
    def setUp(self):
        self.case = json.loads(Path("example.json").read_text())

    def test_rules(self):
        self.assertEqual(review(self.case), {"decision": "approve", "evidence": ["s1"]})
        self.case["site"] = "Elm"
        first = review(self.case)
        first["evidence"].append("mutated")
        self.assertEqual(review(self.case), referral())

    def test_model_paths(self):
        for raw, status in [
            ("broken", "invalid_output"),
            (json.dumps(referral()), "accepted"),
            ('{"decision":"approve","evidence":["s1"]}', "accepted"),
        ]:
            self.assertEqual(assess(self.case, raw)["status"], status)

    def test_receipt(self):
        receipt = json.loads(Path("results.json").read_text())
        score(receipt)
        receipt["rows"][0]["model"]["status"] = "service_error"
        with self.assertRaisesRegex(ValueError, "service errors"):
            score(receipt)
        receipt["fixture_sha256"] = ""
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            score(receipt)

    def test_duplicate(self):
        self.case["events"] *= 2
        with self.assertRaises(ValueError):
            review(self.case)

    @patch("reviewer.LOCAL.open", side_effect=TimeoutError)
    def test_timeout(self, _):
        original = json.dumps(self.case)
        result = review(self.case, "test")
        self.assertEqual(result["decision"], "refer")
        self.assertEqual(result["reason"], "TimeoutError")
        self.assertEqual(original, json.dumps(self.case))

    @patch("reviewer.LOCAL.open")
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
