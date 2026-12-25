"""Exercise the live planner against real local commits and offline GitHub responses."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import live_review
import merge_plan
import team_demo


class LiveReviewTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name)
        team_demo.create(self.repo)
        team_demo.resolve_copy(self.repo)
        self.spec = team_demo.manifest(self.repo)
        self.branch = "integration/guide"
        self.base = merge_plan.read(self.repo, "rev-parse", "main")

    def fetch(self, endpoint):
        name = endpoint.split("/git/ref/heads/")[1]
        sha = merge_plan.read(self.repo, "rev-parse", name)
        return dict(ref="refs/heads/" + name, object=dict(type="commit", sha=sha))

    def collect(self, get, project, branch, sha, workflow, job):
        return team_demo.combined_packet(sha), "success"

    def run_plan(self, **options):
        return live_review.review(self.repo, self.spec, self.fetch, self.collect, **options)

    def test_preview_prepare_and_review(self):
        preview = self.run_plan()
        with self.assertRaisesRegex(ValueError, "live plan changed"):
            self.run_plan(prepare=self.branch, expect=preview["plan_id"], job="Another job")
        prepared = self.run_plan(prepare=self.branch, expect=preview["plan_id"])
        checked = self.run_plan(candidate=self.branch)
        self.assertEqual(checked["next_step"], "request_human_review")
        checks = checked["github"]["checks"]
        self.assertEqual(len(checks), 4)
        self.assertEqual(checks[-1]["head"], prepared["prepared"]["head"])
        self.assertEqual(checked["merge_readiness"], "not_evaluated")
        self.assertEqual(merge_plan.read(self.repo, "rev-parse", "main"), self.base)
        self.collect = lambda *args: (None, "not found")
        self.assertEqual(self.run_plan(candidate=self.branch)["combined_ci"], "Unknown")

    def test_missing_live_check_ignores_passing_manifest(self):
        self.collect = lambda *args: (None, "skipped")
        plan = self.run_plan()
        self.assertEqual(plan["next_step"], "check_branch_evidence")
        self.assertTrue(all(row["ci"]["status"] == "Unknown" for row in plan["changes"]))
        with self.assertRaisesRegex(ValueError, "must pass"):
            self.run_plan(prepare=self.branch, expect=plan["plan_id"])
        self.assertNotIn(self.branch, merge_plan.read(self.repo, "show-ref"))

    def test_remote_moves_during_lookup(self):
        original = self.fetch
        count = 0

        def fetch(endpoint):
            nonlocal count
            data = original(endpoint)
            if endpoint.endswith("/main"):
                count += 1
                if count == 2:
                    data["object"]["sha"] = "a" * 40
            return data

        self.fetch = fetch
        with self.assertRaisesRegex(ValueError, "GitHub head changed"):
            self.run_plan()

    def test_refs_only(self):
        self.collect = None
        result = self.run_plan()
        self.assertEqual(result["heads"]["refs/heads/main"], self.base)
        self.assertEqual(result["next_step"], "collect_ci")

    def test_gh_failure_is_redacted(self):
        with patch("live_review.subprocess.run", side_effect=subprocess.TimeoutExpired("sensitive", 30)) as run:
            with self.assertRaises(ValueError) as error:
                live_review.get("repos/example/atlas")
            self.assertNotIn("sensitive", str(error.exception))
            self.assertEqual(run.call_args.args[0], ["gh", "api", "--hostname", "github.com",
                                                      "--method", "GET", "repos/example/atlas"])

    def test_earlier_source_fails_while_collecting_later_branch(self):
        plan = self.run_plan()
        self.run_plan(prepare=self.branch, expect=plan["plan_id"])
        first, second = [c["branch"] for c in self.spec["changes"][:2]]
        rerun = False

        def collect(get, project, branch, sha, workflow, job):
            nonlocal rerun
            if branch == second:
                rerun = True
            packet = team_demo.combined_packet(sha)
            if branch == first and rerun:
                packet["target"]["attempt"] = 2
                packet["observations"][0].update(attempt=2, conclusion="failure")
            return packet, "collected"

        self.collect = collect
        with self.assertRaisesRegex(ValueError, "CI changed"):
            self.run_plan(candidate=self.branch)

    def test_new_passing_attempt_invalidates_preparation(self):
        plan = self.run_plan()
        first = self.spec["changes"][0]["branch"]
        calls = 0

        def collect(get, project, branch, sha, workflow, job):
            nonlocal calls
            packet = team_demo.combined_packet(sha)
            if branch == first:
                calls += 1
                packet["target"]["attempt"] = calls
                packet["observations"][0]["attempt"] = calls
            return packet, "success"

        self.collect = collect
        with self.assertRaisesRegex(ValueError, "CI changed"):
            self.run_plan(prepare=self.branch, expect=plan["plan_id"])
        self.assertNotIn(self.branch, merge_plan.read(self.repo, "show-ref"))

    def test_candidate_result_disappears_on_recheck(self):
        plan = self.run_plan()
        self.run_plan(prepare=self.branch, expect=plan["plan_id"])
        seen = False

        def collect(get, project, branch, sha, workflow, job):
            nonlocal seen
            if branch == self.branch:
                if seen:
                    return None, "no matching job"
                seen = True
            return team_demo.combined_packet(sha), "success"

        self.collect = collect
        with self.assertRaisesRegex(ValueError, "CI changed"):
            self.run_plan(candidate=self.branch)
