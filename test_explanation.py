import json
from pathlib import Path
import subprocess
import sys
import unittest

from explain import explain
from reviewer import route


class StaffExplanation(unittest.TestCase):
    def test_mixed_evidence_at_cli(self):
        result = subprocess.check_output(
            [sys.executable, "explain.py", "example-hold.json", "--rules-only"],
            text=True,
        )
        self.assertEqual(result.splitlines(), [
            "Hold for a supervisor.",
            "'The customer was notified': Needs a record that the customer notification was delivered.",
        ])

    def test_delivered_and_unrecognised(self):
        case = json.loads(Path("example-hold.json").read_text())
        case["events"][-1]["state"] = "delivered"
        self.assertEqual(explain(route(case, None)), "Ready to send. Supporting records: n1, s1")
        case["message"] += " We guarantee a response in ten minutes."
        self.assertIn("could not verify this wording", explain(route(case, None)))
