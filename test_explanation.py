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
            "“The customer was notified” — The notification is still queued (n1).",
        ])

    def test_delivered_and_unrecognised(self):
        case = json.loads(Path("example-hold.json").read_text())
        case["events"][-1]["state"] = "delivered"
        case["events"].append(dict(case["events"][-1], id="n2"))
        self.assertEqual(explain(route(case, None)).splitlines(), [
            "Ready to send.",
            "“Atrium can reopen” — s1",
            "“The customer was notified” — n1, n2",
        ])
        case["message"] += " We guarantee a response in ten minutes."
        self.assertIn("could not verify this wording", explain(route(case, None)))

    def test_only_current_queued_record_is_shown(self):
        case = json.loads(Path("example-hold.json").read_text())
        notice = case["events"][-1]
        for changes in [{"room": "Other"}, {"site": "Other"}, {"minute": 61}]:
            with self.subTest(changes=changes):
                case["events"][-1] = dict(notice, **changes)
                self.assertNotIn("still queued", explain(route(case, None), case))
        case["events"][-1] = notice
        case["events"].append(dict(notice, id="n2", state="delivered"))
        self.assertNotIn("still queued", explain(route(case, None), case))

    def test_unavailable_or_unusable_model(self):
        from unittest.mock import patch

        case = json.loads(Path("example.json").read_text())
        case["message"] = "Atrium may now reopen."
        with patch("reviewer.request_labels", side_effect=OSError):
            self.assertIn("unavailable", explain(route(case)))
        self.assertIn("unusable answer", explain(route(case, replay=True, raw="invalid")))

    def test_empty_clause(self):
        case = json.loads(Path("example.json").read_text())
        case["message"] += "."
        output = explain(route(case, None))
        self.assertIn("Hold for a supervisor", output)
        self.assertIn("Check the punctuation", output)
