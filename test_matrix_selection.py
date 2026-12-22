"""Exact matrix-job selection using fabricated GitHub Actions responses."""
import unittest
from unittest.mock import Mock

import github_ci
import replay


PROJECT = "atlas/demo"
BRANCH = "codex/change"
SHA = "a" * 40
WORKFLOW = ".github/workflows/team-ci.yml"
JOB = "Verify (3.12)"


def runs(*rows):
    return {"total_count": len(rows), "workflow_runs": list(rows)}


def jobs(*rows):
    return {"total_count": len(rows), "jobs": list(rows)}


class MatrixSelectionTests(unittest.TestCase):
    def setUp(self):
        repo = {"full_name": PROJECT}
        self.run = {
            "id": 42,
            "event": "push",
            "path": WORKFLOW,
            "head_branch": BRANCH,
            "head_sha": SHA,
            "repository": repo,
            "head_repository": repo,
            "run_attempt": 2,
            "status": "completed",
            "conclusion": "success",
        }
        self.matrix_jobs = (
            {"name": "Verify (3.11)", "conclusion": "success"},
            {"name": JOB, "conclusion": "success"},
            {"name": "Verify (3.13)", "conclusion": "success"},
        )

    def collect(self, job_rows):
        get = Mock(side_effect=[runs(self.run), jobs(*job_rows), runs(self.run)])
        return github_ci.collect(
            get, PROJECT, BRANCH, SHA, WORKFLOW, JOB
        )

    def test_selects_exact_passing_matrix_job_among_passing_siblings(self):
        packet, _ = self.collect([
            dict(row, run_id=42, head_sha=SHA, run_attempt=2, head_branch=BRANCH,
                 status="completed")
            for row in self.matrix_jobs
        ])

        self.assertEqual(packet["source"]["job"], JOB)
        self.assertEqual(packet["source"]["job_conclusion"], "success")
        self.assertEqual(replay.derive(packet)["status"], "Passed")

    def test_passing_siblings_do_not_override_requested_job_failure(self):
        rows = [
            dict(row, run_id=42, head_sha=SHA, run_attempt=2, head_branch=BRANCH,
                 status="completed")
            for row in self.matrix_jobs
        ]
        rows[1]["conclusion"] = "failure"

        packet, _ = self.collect(rows)

        self.assertEqual(packet["source"]["job"], JOB)
        self.assertEqual(replay.derive(packet)["status"], "Failed")

    def test_passing_siblings_do_not_substitute_for_missing_job(self):
        rows = [
            dict(row, run_id=42, head_sha=SHA, run_attempt=2, head_branch=BRANCH,
                 status="completed")
            for row in self.matrix_jobs
            if row["name"] != JOB
        ]

        packet, reason = self.collect(rows)

        self.assertIsNone(packet)
        self.assertTrue(reason)

    def test_passing_siblings_do_not_substitute_for_stale_attempt_job(self):
        rows = [
            dict(row, run_id=42, head_sha=SHA, run_attempt=2, head_branch=BRANCH,
                 status="completed")
            for row in self.matrix_jobs
            if row["name"] != JOB
        ]
        rows.append(dict(self.matrix_jobs[1], run_id=42, head_sha=SHA,
                         run_attempt=1, head_branch=BRANCH, status="completed"))

        packet, reason = self.collect(rows)

        self.assertIsNone(packet)
        self.assertTrue(reason)


if __name__ == "__main__":
    unittest.main()
