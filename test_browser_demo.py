"""Cross-check the site against the public Python workflow and aggregate CSV."""
import csv
import json
import unittest

import build_demo
import replay


class BrowserDemoTest(unittest.TestCase):
    def setUp(self):
        self.html = build_demo.render()
        self.data = json.loads(self.html.split("const data=", 1)[1].split(";\n", 1)[0])

    def test_generated_page_current(self):
        self.assertEqual(build_demo.OUTPUT.read_bytes(), self.html.encode())
        self.assertNotIn("@@DEMO@@", self.html)
        self.assertIn("default-src 'none'", self.html)
        self.assertNotIn("<script src=", self.html)
        self.assertNotIn("fetch(", self.html)

    def test_three_targets_and_all_recommendations(self):
        atlas = self.data["atlas"]
        packet = json.loads((build_demo.ROOT / "demo/atlas.json").read_text())
        self.assertEqual(atlas["target"], packet["target"]["run_id"])
        self.assertEqual([c["run"] for c in atlas["cases"]], [728, 729, 730])
        for case in atlas["cases"]:
            packet["target"]["run_id"] = case["run"]
            self.assertEqual(case["status"], replay.derive(packet)["status"])
            for action in replay.OPTIONS:
                self.assertIn(f'data-action="{action}"', self.html)
                self.assertEqual(case["allowed"] == action, bool(replay.enforce(packet, action)))

    def test_order_conditions(self):
        modes = self.data["replay"]
        self.assertEqual(set(modes), {"same", "both", "text", "schema"})
        with (build_demo.ROOT / "reports/order45.csv").open() as handle:
            rows = [row for row in csv.DictReader(handle)
                    if row["sample"] == "Assigned" and row["format"] == "Both formats"]
        self.assertEqual(len(rows), 4)
        for row in rows:
            mode = row["condition"]
            self.assertIn(f'data-mode="{mode}"', self.html)
            for field, number in modes[mode].items():
                self.assertEqual(number, int(row[field]))
            self.assertEqual(modes[mode]["flips"], 36 if mode in ("text", "both") else 0)
