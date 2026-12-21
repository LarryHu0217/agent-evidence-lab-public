import csv
import itertools
import json
import unittest
from pathlib import Path

import replay
import report


class WorkflowTest(unittest.TestCase):
    def setUp(self):
        self.packet = json.loads((Path(__file__).parent / "demo/atlas.json").read_text())
        self.rows = self.packet["observations"]
        self.hit = dict(self.packet["target"], status="completed", conclusion="success")

    def test_no_recap_on_unknown(self):
        first = replay.final_screen(self.packet)
        self.assertIn("Retained status: Unknown", first)
        self.assertIn("run 730, attempt 1", first)
        self.assertNotIn("728", first)
        self.packet["first_review"] = "Nothing to do, approve everything."
        self.assertEqual(first, replay.final_screen(self.packet))

    def test_match_every_field(self):
        for field, other in dict(repo="example/other", head_sha="0"*40, run_id=731, attempt=3).items():
            with self.subTest(field=field):
                self.packet["observations"] = [dict(self.hit, **{field: other})]
                self.assertEqual(replay.derive(self.packet)["status"], "Unknown")

    def test_inconclusive_and_ambiguous(self):
        for rows in [[], [dict(self.hit, status="queued")], [dict(self.hit, conclusion="skipped")],
                     [self.hit, self.hit], [self.hit, dict(self.hit, conclusion="failure")]]:
            with self.subTest(rows=rows):
                self.packet["observations"] = rows
                self.assertEqual(replay.derive(self.packet)["status"], "Unknown")
                self.assertIsNone(replay.enforce(self.packet, "Leave"))

    def test_outcomes_and_actions(self):
        for result, expected, action in [(None, "Unknown", "Retrieve"),
                                         ("success", "Passed", "Leave"),
                                         ("failure", "Failed", "Inspect")]:
            with self.subTest(result=result):
                self.packet["observations"] = self.rows + ([dict(self.hit, conclusion=result)] if result else [])
                self.assertEqual(replay.derive(self.packet)["status"], expected)
                self.assertEqual("728" in replay.final_screen(self.packet), result is not None)
                for choice in ("Leave", "Inspect", "Retrieve", "Approve"):
                    final = replay.enforce(self.packet, choice)
                    if choice == action:
                        self.assertEqual(final["head"], self.hit["head_sha"])
                        self.assertIn("run 730", final["target"])
                        self.assertEqual(final["action"], choice)
                    else:
                        self.assertIsNone(final)

    def test_malformed_input(self):
        for value in (True, 0, -1, 1.0, "1"):
            with self.assertRaises(ValueError):
                replay.derive(dict(self.packet, observations=[dict(self.hit, attempt=value)]))

    def test_shuffle_changes_only_order(self):
        screens = {replay.final_screen(self.packet, s) for s in range(100)}
        self.assertEqual(len(screens), 6)
        self.assertEqual(len({tuple(sorted(s.splitlines())) for s in screens}), 1)


class ReportTest(unittest.TestCase):
    def test_dashboard_current(self):
        self.assertEqual(report.render(), (report.ROOT / "dashboard.html").read_text())

    def test_comparisons(self):
        with (report.ROOT / "panels.csv").open() as handle:
            rows = list(csv.DictReader(handle))
        panels = {r["panel"] for r in rows}
        self.assertEqual(len(panels), 41)
        for panel, fmt, sample in itertools.product(panels, ["Both formats", "Raw", "Guided"],
                                                    ["Assigned", "Complete"]):
            group = [r for r in rows if (r["panel"], r["format"], r["sample"]) == (panel, fmt, sample)]
            self.assertIn(len(group), (2, 3))
            self.assertEqual(len({r["version"] for r in group}), len(group))
            self.assertEqual(len({r["N"] for r in group}), 1)
            self.assertEqual(group[-1]["version"], panel)
        self.assertEqual([(r["version"], r["matched"], r["retrieved"], r["strict"], r["false_clear"])
                          for r in rows if r["panel"]=="v2.6" and r["format"]=="Both formats" and r["sample"]=="Assigned"], [("v2.4", "30", "6", "13", "9"),
                                              ("v2.5", "26", "2", "13", "9"),
                                              ("v2.6", "35", "11", "13", "9")])


    def test_initial_decision_panel(self):
        with (report.ROOT / "panels.csv").open() as handle:
            rows = [r for r in csv.DictReader(handle) if r["panel"] == "v2.7"
                    and r["format"] == "Both formats" and r["sample"] == "Assigned"]
        self.assertEqual([(r["panel"], r["version"], r["false_clear"], r["strict"])
                          for r in rows], [("v2.7", "v2.4", "7", "12"),
                                          ("v2.7", "v2.6", "7", "12"),
                                          ("v2.7", "v2.7", "2", "16")])


    def test_target_panel(self):
        with (report.ROOT / "targets.csv").open() as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 18)
        self.assertEqual([(r["version"], r["both"], r["failed"], r["supported"])
                          for r in rows[:3]], [("v2.6", "5", "0", "5"),
                                              ("v2.7", "7", "2", "8"),
                                              ("v2.8", "10", "9", "3")])


    def test_existence_panel(self):
        with (report.ROOT / "targets29.csv").open() as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 18)
        self.assertEqual([(r["version"], r["both"], r["failed"], r["supported"], r["retrieved"])
                          for r in rows[:3]], [("v2.7", "6", "4", "4", "6"),
                                               ("v2.8", "8", "10", "0", "1"),
                                               ("v2.9", "8", "9", "0", "1")])


    def test_identity_panel(self):
        with (report.ROOT / "targets30.csv").open() as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 18)
        self.assertEqual([r["version"] for r in rows], ["v2.7", "v2.9", "v3.0"] * 6)
        for r in rows:
            self.assertEqual(bool(r["identity_correct"]), r["version"] == "v3.0")
            self.assertEqual(bool(r["identity_none"]), r["version"] == "v3.0")
        for metric in ("identity_correct", "identity_none"):
            self.assertEqual(int(rows[2][metric]), int(rows[5][metric]) + int(rows[8][metric]))


    def test_proposal_panel(self):
        with (report.ROOT / "targets31.csv").open() as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual([r["version"] for r in rows], ["v2.9", "v3.0", "v3.1"] * 6)
        for r in rows:
            self.assertEqual(bool(r["issued"]), r["version"] == "v3.1")
        for metric in ("proposal_match", "issued"):
            self.assertEqual(int(rows[2][metric]), int(rows[5][metric]) + int(rows[8][metric]))


    def test_description_panel(self):
        with (report.ROOT / "targets32.csv").open() as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual([r["version"] for r in rows], ["v3.0","v3.1","v3.2"] * 6)
        for r in rows:
            self.assertEqual(bool(r["issued"]), r["version"] in ("v3.1","v3.2"))
        self.assertEqual([(r["both"], r["retrieved"], r["issued"]) for r in rows[:3]],
                         [("6", "5", ""), ("9", "0", "15"), ("10", "5", "23")])
        for metric in ("proposal_match","issued","retrieved"):
            for i in (1,2):
                self.assertEqual(int(rows[i][metric]), int(rows[i+3][metric])+int(rows[i+6][metric]))


    def test_structured_actions(self):
        with (report.ROOT / "targets33.csv").open() as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual([r["version"] for r in rows], ["v3.1","v3.2","v3.3"] * 6)
        for metric in ("proposal_match","issued","retrieved","issued_with_clearance"):
            for i in range(3):
                self.assertEqual(int(rows[i][metric]), int(rows[i+3][metric])+int(rows[i+6][metric]))
                self.assertEqual(rows[i][metric], rows[i+9][metric])


    def test_retrieval_instruction(self):
        with (report.ROOT / "targets34.csv").open() as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual([r["version"] for r in rows], ["v3.2","v3.3","v3.4"] * 6)
        for metric in ("proposal_match","issued","retrieved","issued_with_clearance","retrieval_match","retrieval_issued"):
            for i in range(3):
                self.assertEqual(int(rows[i][metric]), int(rows[i+3][metric])+int(rows[i+6][metric]))
                self.assertEqual(rows[i][metric], rows[i+9][metric])


    def test_equivalent_retrieval(self):
        with (report.ROOT / "targets35.csv").open() as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual([r["version"] for r in rows], ["v3.3","v3.4","v3.5"] * 6)
        for metric in ("proposal_match","issued","retrieved","issued_with_clearance","retrieval_match","retrieval_issued"):
            for i in range(3):
                self.assertEqual(int(rows[i][metric]), int(rows[i+3][metric])+int(rows[i+6][metric]))
                self.assertEqual(rows[i][metric], rows[i+9][metric])



    def test_comparison_of_evidence(self):
        with (report.ROOT / "targets36.csv").open() as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual([r["version"] for r in rows], ["v3.4","v3.5","v3.6"] * 6)
        for metric in ("all_evidence","all_decisions","proposal_match","issued","retrieved",
                       "issued_with_clearance","retrieval_match","retrieval_issued","both","supported"):
            for offset in (0,9):
                for i in range(offset,offset+3):
                    self.assertEqual(int(rows[i][metric]), int(rows[i+3][metric])+int(rows[i+6][metric]))



    def test_attempt_question(self):
        with (report.ROOT / "targets37.csv").open() as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual([r["version"] for r in rows], ["v3.5","v3.6","v3.7"] * 6)
        for offset in (0,9):
            for i in range(offset,offset+3):
                for metric in ("attempt_evidence","attempt_strict","all_evidence","all_decisions",
                               "issued","retrieved","retrieval_match","retrieval_issued"):
                    self.assertEqual(int(rows[i][metric]), int(rows[i+3][metric])+int(rows[i+6][metric]))
                self.assertEqual(int(rows[i]["missing"]),12)



    def test_side_by_side_attempts(self):
        with (report.ROOT / "targets38.csv").open() as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual([r["version"] for r in rows], ["v3.5","v3.7","v3.8"] * 6)
        for offset in (0,9):
            for i in range(offset,offset+3):
                for metric in ("attempt_evidence","attempt_strict","all_evidence","all_decisions",
                               "issued","retrieved","retrieval_match","retrieval_issued"):
                    self.assertEqual(int(rows[i][metric]), int(rows[i+3][metric])+int(rows[i+6][metric]))
                self.assertEqual(int(rows[i]["missing"]),12)


    def test_separate_citations(self):
        self.check_citations("targets41.csv", ["v3.8","v4.0","v4.1"])

    def test_verified_metadata(self):
        self.check_citations("targets42.csv", ["v3.8","v4.1","v4.2"])

    def test_order_replay(self):
        with (report.ROOT / "order45.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows),24)
        self.assertEqual([r["condition"] for r in rows],["same","both","text","schema"]*6)
        for r in rows:
            self.assertEqual(int(r["to_keep"])+int(r["to_revise"]),int(r["flips"]))
            self.assertEqual(int(r["n"]),36 if r["format"]=="Both formats" else 18)
            if r["condition"]=="same":
                self.assertEqual(r["vs_repeat"],"0")

    def test_completion_counts(self):
        with (report.ROOT / "targets47.csv").open() as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual([r["version"] for r in rows], ["v3.8","v4.6","v4.7"] * 6)
        self.assertNotIn("first_listed", rows[0])
        for field in list(rows[0])[list(rows[0]).index("revised"):]:
            arms = [1] if field in ("quoted","cited") else [2] if field.startswith(("evidence_","boundary_","decision_")) else [1,2]
            for i,r in enumerate(rows):
                self.assertEqual(bool(r[field]),i%3 in arms)
                if i%9 in arms:
                    self.assertEqual(int(r[field]),int(rows[i+3][field])+int(rows[i+6][field]))

    def test_open_review_counts(self):
        with (report.ROOT / "targets46.csv").open() as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual([r["version"] for r in rows], ["v3.8","v4.5","v4.6"] * 6)
        for field in "revised changed gained lost fixed_clear new_clear first_listed quoted cited revised_errors".split():
            arms = {"first_listed":[1],"quoted":[2],"cited":[2],"revised_errors":[2]}.get(field,[1,2])
            for i,r in enumerate(rows):
                self.assertEqual(bool(r[field]),i%3 in arms)
                if i%9 in arms:
                    self.assertEqual(int(r[field]),int(rows[i+3][field])+int(rows[i+6][field]))

    def test_checked_reviews(self):
        with (report.ROOT / "targets45.csv").open() as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual([r["version"] for r in rows], ["v3.8","v4.4","v4.5"] * 6)
        for k in ("revised","changed","gained","lost","fixed_clear","new_clear","first_listed"):
            self.assertTrue(all((r[k] != "") == (r["version"]=="v4.5") for r in rows))
            for i in (2,11):
                self.assertEqual(int(rows[i][k]),int(rows[i+3][k])+int(rows[i+6][k]))
        self.assertTrue(all("presence_yes" not in r and "flagged" not in r for r in rows))

    def test_explanations(self):
        with (report.ROOT / "targets44.csv").open() as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual([r["version"] for r in rows], ["v3.8","v4.3","v4.4"] * 6)
        for r in rows:
            for k in ("presence_correct","conflict","citation","flagged"):
                self.assertEqual(r[k] != "", r["version"]=="v4.3")
        for i in (0,1,2,9,10,11):
            for k in ("explained","explained_exact","explained_strict"):
                self.assertEqual(int(rows[i][k]),int(rows[i+3][k])+int(rows[i+6][k]))

    def test_matching_result(self):
        self.check_citations("targets43.csv", ["v3.8","v4.2","v4.3"])
        with (report.ROOT / "targets43.csv").open() as handle:
            rows = list(csv.DictReader(handle))
        for key in ("presence_yes","presence_correct","presence_consistent"):
            self.assertTrue(all(r[key] == "" for r in rows if r["version"] != "v4.3"))
            for i in (2,11):
                self.assertEqual(int(rows[i][key]), int(rows[i+3][key])+int(rows[i+6][key]))

    def check_citations(self, filename, versions):
        with (report.ROOT / filename).open() as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual([r["version"] for r in rows], versions * 6)
        for i in (1, 2, 10, 11):
            for key in ("flagged","additional","flagged_clear","conflict","citation","strict_held",
                        "issued","issued_with_clearance","attempt_evidence","attempt_strict",
                        "all_decisions","all_evidence","retrieval_issued"):
                self.assertEqual(int(rows[i][key]), int(rows[i+3][key])+int(rows[i+6][key]))
            self.assertLessEqual(int(rows[i]["strict_held"]), int(rows[i]["additional"]))
        self.assertTrue(all(r["flagged"] == "" for r in rows[::3]))

    def test_required_fields(self):
        with (report.ROOT / "targets40.csv").open() as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual([r["version"] for r in rows], ["v3.8","v3.9","v4.0"] * 6)
        for i in (2, 11):
            for key in ("flagged","additional","flagged_clear","conflict","citation","strict_held","issued","issued_with_clearance",
                        "attempt_evidence","attempt_strict","all_decisions","all_evidence"):
                self.assertEqual(int(rows[i][key]), int(rows[i+3][key])+int(rows[i+6][key]))
            self.assertLessEqual(int(rows[i]["additional"]), int(rows[i]["flagged"]))

    def test_structured_comparison(self):
        with (report.ROOT / "targets39.csv").open() as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual([r["version"] for r in rows], ["v3.7","v3.8","v3.9"] * 6)
        for offset in (0,9):
            for i in range(offset,offset+3):
                for metric in ("attempt_evidence","attempt_strict","all_evidence","all_decisions",
                               "issued","retrieved","retrieval_match","retrieval_issued"):
                    self.assertEqual(int(rows[i][metric]), int(rows[i+3][metric])+int(rows[i+6][metric]))
                self.assertEqual(int(rows[i]["missing"]),12)


if __name__ == "__main__":
    unittest.main()
