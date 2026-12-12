import json
import unittest
from pathlib import Path
from unittest.mock import patch

from reviewer import review, route, referral
from score import score


class ReviewerTests(unittest.TestCase):
    def setUp(self):
        self.case = json.loads(Path("example.json").read_text())

    @patch(
        "reviewer.request_labels", side_effect=AssertionError("unexpected model call")
    )
    def test_known_approve_and_missing_evidence(self, _):
        self.assertEqual(review(self.case), {"decision": "approve", "evidence": ["s1"]})
        self.case["events"].clear()
        self.case["message"] += " The charge was reimbursed."
        self.assertEqual(review(self.case), referral())

    @patch("reviewer.request_labels", return_value='{"labels":["reopen"]}')
    def test_unfamiliar(self, model):
        self.case["message"] = "Atrium may now reopen."
        self.assertEqual(review(self.case, None), referral())
        self.assertEqual(review(self.case)["decision"], "approve")
        model.assert_called_once()
        self.case["message"] = "Atrium may now reopen indefinitely."
        self.assertEqual(review(self.case), referral())

    def test_regressions(self):
        for row in json.loads(Path("scope_regressions.json").read_text()):
            c = row["input"]
            trace = route(c, replay=True, raw='{"labels":["reopen"]}')
            self.assertEqual(trace["final"], referral())

    @patch("reviewer.request_labels", side_effect=TimeoutError)
    def test_outage(self, _):
        self.case["message"] = "Atrium may now reopen."
        self.assertEqual(review(self.case), {**referral(), "reason": "TimeoutError"})

    def test_malformed_and_incomplete(self):
        self.case["message"] = "Atrium may now reopen and the invoice was settled."
        for raw in ("broken", '{"labels":["reopen"]}'):
            self.assertEqual(
                route(self.case, replay=True, raw=raw)["status"], "invalid_output"
            )

    def test_receipt(self):
        data = json.loads(Path("results.json").read_text())
        score(data)
        data["rows"][0]["model"]["status"] = "service_error"
        with self.assertRaisesRegex(ValueError, "service errors"):
            score(data)
        data["fixture_sha256"] = ""
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            score(data)
