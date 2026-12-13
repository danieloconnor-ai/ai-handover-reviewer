import unittest

from build_demo import OUTPUT, render


class DemoTest(unittest.TestCase):
    def test_published_scenario_matches_rules(self):
        self.assertEqual(OUTPUT.read_text(), render(),
                         "Refresh the published scenario with python3 build_demo.py")

    def test_browser_snapshots_have_one_record_per_subject(self):
        import json

        source = OUTPUT.read_text().split("const scenario = ", 1)[1]
        snapshots = json.loads(source.strip().removesuffix(";"))
        for snapshot in snapshots.values():
            self.assertCountEqual(
                [event["type"] for event in snapshot["events"]],
                ["inspection", "notice"],
            )
