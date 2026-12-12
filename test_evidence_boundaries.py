"""Exercise the public CLI as records change under the same customer message."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class EvidenceBoundaryTests(unittest.TestCase):
    def test_compound_handover(self):
        case = json.loads(Path("example.json").read_text())
        case["message"] += " The customer was notified."
        inspection = case["events"][0]
        notice = {**inspection, "id": "n1", "type": "notice", "state": "delivered"}
        approved = {"decision": "approve", "evidence": ["n1", "s1"]}
        referred = {"decision": "refer", "evidence": []}
        variants = [
            ("delivered at cutoff", [notice], approved),
            ("missing", [], referred),
            ("other site", [{**notice, "site": "Cedar"}], referred),
            ("other room", [{**notice, "room": "Lobby"}], referred),
            ("one minute later", [{**notice, "minute": case["cutoff"] + 1}], referred),
            ("queued", [{**notice, "state": "queued"}], referred),
            (
                "conflicting latest receipts",
                [notice, {**notice, "id": "n2", "state": "queued"}],
                referred,
            ),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "handover.json"
            for label, notices, expected in variants:
                with self.subTest(label=label):
                    case["events"] = [inspection, *notices]
                    path.write_text(json.dumps(case))
                    output = subprocess.check_output(
                        [sys.executable, "reviewer.py", str(path), "--rules-only"],
                        text=True,
                    )
                    self.assertEqual(json.loads(output), expected)
