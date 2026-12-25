import tempfile
import unittest

import merge_plan as mp
import team_demo as demo


class CandidateHistoryTest(unittest.TestCase):
    def test_passing_ci_and_same_tree_do_not_excuse_reordered_merges(self):
        with tempfile.TemporaryDirectory() as repo:
            demo.create(repo)
            demo.resolve_copy(repo)
            spec = demo.manifest(repo)
            expected = mp.rehearse(repo, spec)

            # Keep the last source in place so a tip-only check would miss the swap.
            first, second, last = spec["changes"]
            reordered = dict(spec, changes=[second, first, last])
            preview = mp.rehearse(repo, reordered)
            branch = "integration/reordered"
            candidate = mp.rehearse(repo, reordered, branch, preview["plan_id"])
            head = candidate["prepared"]["head"]
            self.assertEqual(mp.read(repo, "rev-parse", head + "^{tree}"), expected["tree"])

            packet = demo.combined_packet(head)
            self.assertEqual(mp.ci_result(packet, spec["project"], head)["status"], "Passed")
            with self.assertRaisesRegex(ValueError, "planned source heads in order"):
                mp.check_candidate(repo, spec, branch, packet)

    def test_rejects_wrong_intermediate_tree_even_if_later_merge_repairs_it(self):
        with tempfile.TemporaryDirectory() as repo:
            demo.create(repo)
            demo.resolve_copy(repo)
            spec = demo.manifest(repo)
            plan = mp.rehearse(repo, spec)
            good = mp.rehearse(repo, spec, "integration/good", plan["plan_id"])
            tip = good["prepared"]["head"]
            # Copy the exact parents but omit the second change until the final merge.
            first = mp.read(repo, "rev-parse", tip + "~2")
            second = mp.read(repo, "rev-parse", tip + "^1^2")
            last = mp.read(repo, "rev-parse", tip + "^2")
            wrong = mp.read(repo, "commit-tree", first + "^{tree}", "-p", first,
                            "-p", second, "-m", "Omit second change")
            repaired = mp.read(repo, "commit-tree", plan["tree"], "-p", wrong,
                               "-p", last, "-m", "Restore final contents")
            mp.git(repo, "branch", "integration/repaired", repaired)
            with self.assertRaisesRegex(ValueError, "intermediate"):
                mp.check_candidate(repo, spec, "integration/repaired", demo.combined_packet(repaired))
