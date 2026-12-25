"""Mocked GitHub Actions responses. No remote repository needed."""
import unittest
from unittest.mock import Mock, call

import github_ci
import replay


PROJECT = "atlas/demo"
BRANCH = "codex/change"
SHA = "a" * 40
WORKFLOW = ".github/workflows/team-ci.yml"
ARGS = PROJECT, BRANCH, SHA, WORKFLOW, "Verify"
ROOT = "repos/atlas/demo/actions/runs"
RUNS = f"{ROOT}?head_sha={SHA}&event=push&per_page=100"
JOBS = f"{ROOT}/42/attempts/2/jobs?per_page=100"


def runs(*rows):
    return dict(total_count=len(rows), workflow_runs=list(rows))


def jobs(*rows):
    return dict(total_count=len(rows), jobs=list(rows))


class CollectTests(unittest.TestCase):
    def setUp(self):
        repo = dict(full_name=PROJECT)
        self.run = dict(id=42, event="push", path=WORKFLOW, head_branch=BRANCH,
                        head_sha=SHA, repository=repo, head_repository=repo,
                        run_attempt=2, status="completed", conclusion="success")
        self.job = dict(name="Verify", run_id=42, head_sha=SHA, run_attempt=2,
                        head_branch=BRANCH, status="completed", conclusion="success")

    def unknown(self, *pages):
        packet, reason = github_ci.collect(Mock(side_effect=pages), *ARGS)
        self.assertIsNone(packet)
        self.assertTrue(reason)

    def test_exact_success_and_request_order(self):
        page = runs(dict(self.run, path="other.yml"), dict(self.run, head_branch="other"), self.run)
        get = Mock(side_effect=[page, jobs(dict(self.job, name="Lint"), self.job), page])
        packet, _ = github_ci.collect(get, *ARGS)
        self.assertEqual(get.call_args_list, [call(RUNS), call(JOBS), call(RUNS)])
        self.assertEqual(replay.identity(packet["target"]), (PROJECT, SHA, 42, 2))
        self.assertEqual(replay.derive(packet)["status"], "Passed")

    def test_failure_of_either_is_decisive(self):
        for run, job in (("success", "failure"), ("failure", "success"), ("failure", "failure")):
            with self.subTest(run=run, job=job):
                page = runs(dict(self.run, conclusion=run))
                get = Mock(side_effect=[page, jobs(dict(self.job, conclusion=job)), page])
                packet, _ = github_ci.collect(get, *ARGS)
                self.assertEqual(replay.derive(packet)["status"], "Failed")
                self.assertEqual(packet["source"]["job_conclusion"], job)

    def test_missing_ambiguous_or_truncated(self):
        for page in (runs(), runs(self.run, self.run), dict(runs(self.run), total_count=101),
                     dict(runs(self.run), total_count=True), None, {}, runs(None)):
            self.unknown(page)
        for page in (jobs(), jobs(self.job, self.job), dict(jobs(self.job), total_count=2),
                     jobs(dict(self.job, name="Verify (linux)")), jobs({})):
            self.unknown(runs(self.run), page)

    def test_wrong_or_invalid_workflow(self):
        other = dict(full_name="elsewhere/demo")
        for change in (dict(repository=other), dict(head_repository=other), dict(event="pull_request"),
                       dict(head_sha="b"*40), dict(head_branch="main"), dict(path="team-ci.yml"),
                       dict(id=True), dict(run_attempt=0), dict(status="queued"),
                       dict(conclusion="cancelled")):
            with self.subTest(change=change):
                self.unknown(runs(dict(self.run, **change)))

    def test_aggregate_success_cannot_clear_job(self):
        for change in (dict(head_sha="b"*40), dict(head_branch="main"), dict(run_id=41),
                       dict(run_id=42.0), dict(run_attempt=1), dict(run_attempt=None),
                       dict(status="in_progress"), dict(conclusion="skipped"),
                       dict(conclusion="neutral"), dict(conclusion=None)):
            with self.subTest(change=change):
                self.unknown(runs(self.run), jobs(dict(self.job, **change)))

    def test_recheck_detects_rerun_or_new_match(self):
        for page in (runs(dict(self.run, run_attempt=3)), runs(dict(self.run, id=43)),
                     runs(dict(self.run, conclusion="failure")), runs(self.run, self.run), runs()):
            self.unknown(runs(self.run), jobs(self.job), page)

    def test_api_error_discards_partial_result_and_redacts_details(self):
        for prior in ([], [runs(self.run)], [runs(self.run), jobs(self.job)]):
            get = Mock(side_effect=prior + [ValueError("private details")])
            packet, reason = github_ci.collect(get, *ARGS)
            self.assertIsNone(packet)
            self.assertNotIn("private details", reason)
