import unittest

from build_demo import OUTPUT, render


class DemoTest(unittest.TestCase):
    def test_published_scenario_matches_rules(self):
        self.assertEqual(OUTPUT.read_text(), render(),
                         "Refresh the published scenario with python3 build_demo.py")
