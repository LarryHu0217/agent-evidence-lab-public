import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import merge_plan as mp
import team_demo as demo


class IntegrationTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name)
        demo.create(self.repo)
        self.base = mp.read(self.repo, "rev-parse", "main")
        self.branch = "integration/guide"
        self.spec = demo.manifest(self.repo)

    def prepare(self):
        demo.resolve_copy(self.repo)
        self.spec = demo.manifest(self.repo)
        preview = mp.rehearse(self.repo, self.spec)
        result = mp.rehearse(self.repo, self.spec, self.branch, preview["plan_id"])
        self.assertEqual(preview["tree"], result["tree"])
        return result["prepared"]["head"]

    def test_conflict_does_not_touch_worktree_refs_index_or_objects(self):
        (self.repo / "guide.md").write_text("unfinished")
        refs = mp.read(self.repo, "show-ref")
        index = mp.read(self.repo, "write-tree")
        objects = mp.read(self.repo, "count-objects")
        result = mp.rehearse(self.repo, self.spec)
        self.assertEqual([r["result"] for r in result["changes"]], ["clean","conflict","not_checked"])
        self.assertEqual(result["changes"][1]["conflicts"], ["guide.md"])
        with self.assertRaises(ValueError):
            mp.rehearse(self.repo, self.spec, self.branch, result["plan_id"])
        self.assertEqual(mp.read(self.repo, "show-ref"), refs)
        self.assertEqual(mp.read(self.repo, "count-objects"), objects)
        self.assertEqual(mp.read(self.repo, "write-tree"), index)
        self.assertEqual((self.repo / "guide.md").read_text(), "unfinished")

    def test_preview_uses_disposable_objects(self):
        demo.resolve_copy(self.repo)
        objects = mp.read(self.repo, "count-objects")
        result = mp.rehearse(self.repo, self.spec)
        self.assertEqual(mp.read(self.repo, "count-objects"), objects)
        self.assertEqual(result["outcome"], "clean")
        self.assertEqual(result["changes"][1]["ci"]["status"], "Unknown")
        self.assertIsNone(result["prepared"])

    def test_candidate_keeps_history_and_main_and_requires_own_ci(self):
        head = self.prepare()
        self.assertEqual(mp.read(self.repo, "rev-parse", "main"), self.base)
        self.assertEqual(mp.read(self.repo, "status", "-sb"), "## main")
        self.assertIn("Atlas Docs", mp.read(self.repo, "show", head+":guide.md"))
        self.assertIn("dashboard", mp.read(self.repo, "show", head+":guide.md"))
        self.assertIn("color", mp.read(self.repo, "show", head+":theme.css"))
        for entry in self.spec["changes"]:
            mp.git(self.repo, "merge-base", "--is-ancestor", entry["branch"], head)
        def check(packet):
            return mp.check_candidate(self.repo, self.spec, self.branch, packet)
        for packet in [None,self.spec["changes"][0]["packet"]]:
            self.assertEqual(check(packet)["combined_ci"], "Unknown")
        packet = demo.combined_packet(head)
        self.assertEqual(check(packet)["next_step"], "request_human_review")
        self.assertEqual(check(packet)["merge_readiness"], "not_evaluated")
        packet["observations"][0]["conclusion"] = "failure"
        self.assertEqual(check(packet)["next_step"], "inspect_combined_failure")
        packet["target"]["attempt"] += 1
        self.assertEqual(check(packet)["combined_ci"], "Unknown")

    def test_stale_plan_and_overwrite(self):
        old = mp.rehearse(self.repo, self.spec)
        head = self.prepare()
        with self.assertRaisesRegex(ValueError, "changed"):
            mp.rehearse(self.repo, self.spec, "integration/new", old["plan_id"])
        with self.assertRaisesRegex(ValueError, "exists"):
            mp.rehearse(self.repo, self.spec, self.branch, mp.rehearse(self.repo,self.spec)["plan_id"])
        self.assertEqual(mp.read(self.repo,"rev-parse",self.branch), head)
        mp.git(self.repo,"commit","--allow-empty","-m","Advance main without content changes")
        with self.assertRaisesRegex(ValueError, "base moved"):
            mp.check_candidate(self.repo,self.spec,self.branch,demo.combined_packet(head))

    def test_atomic_prepare_rejects_late_branch_movement(self):
        demo.resolve_copy(self.repo)
        original = mp.git
        plan = mp.rehearse(self.repo,self.spec)
        def raced(repo,*args,**kwargs):
            if args[0] == "update-ref":
                original(self.repo,"branch","-f","sam/style","main")
            return original(repo,*args,**kwargs)
        with patch.object(mp, "git", side_effect=raced), self.assertRaises(ValueError):
            mp.rehearse(self.repo,self.spec,self.branch,plan["plan_id"])
        self.assertEqual(mp.read(self.repo, "rev-parse", "sam/style"), self.base)
        self.assertNotIn(self.branch,mp.read(self.repo,"show-ref"))

    def test_missing_and_stale_evidence(self):
        head = self.prepare()
        proof = demo.combined_packet(head)
        self.spec["changes"][0].pop("packet")
        result = mp.check_candidate(self.repo,self.spec,self.branch,proof)
        self.assertEqual(result["next_step"], "check_branch_evidence")
        proof["target"]["repo"] = "another/project"
        self.assertEqual(mp.check_candidate(self.repo,self.spec,self.branch,proof)["combined_ci"], "Unknown")

    def test_invalid_inputs(self):
        for bad in ["main", "refs/tags/v1", "-bad..ref", "sam/style"]:
            self.spec["changes"][0]["branch"] = bad
            with self.assertRaises(ValueError):
                mp.rehearse(self.repo,self.spec)
        with self.assertRaises(ValueError):
            mp.rehearse(self.repo,self.spec,"main","x")

    def test_cli_from_sample_manifest_to_review(self):
        root = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as folder:
            manifest = Path(folder) / "team.json"
            proof = Path(folder) / "combined.json"
            manifest.write_bytes((root / "demo/team.json").read_bytes())

            def run(*args, expected=0):
                cmd = [sys.executable, root / "merge_plan.py", manifest, "--repo", self.repo, *args]
                result = subprocess.run(cmd, capture_output=True, text=True)
                self.assertEqual(result.returncode, expected, result.stderr)
                return json.loads(result.stdout)

            self.assertEqual(run(expected=1)["changes"][1]["conflicts"], ["guide.md"])
            demo.resolve_copy(self.repo)
            manifest.write_text(json.dumps(demo.manifest(self.repo)))
            plan = run()
            candidate = run("--prepare", self.branch, "--expect", plan["plan_id"])
            proof.write_text(json.dumps(demo.combined_packet(candidate["prepared"]["head"])))
            checked = run("--candidate", self.branch, "--combined-ci", proof)
            self.assertEqual(checked["next_step"], "request_human_review")
            self.assertEqual(mp.read(self.repo, "rev-parse", "main"), self.base)
            self.assertEqual(mp.read(self.repo, "status", "-sb"), "## main")

    def test_cli_candidate_holds_when_ci_is_missing_or_failed(self):
        head = self.prepare()
        planner = Path(__file__).with_name("merge_plan.py")
        with tempfile.TemporaryDirectory() as folder:
            manifest = Path(folder) / "team.json"
            proof = Path(folder) / "combined.json"
            manifest.write_text(json.dumps(self.spec))
            command = [sys.executable, "-B", planner, manifest, "--repo", self.repo,
                       "--candidate", self.branch]
            passed = demo.combined_packet(head)
            failed = demo.combined_packet(head)
            failed["observations"][0]["conclusion"] = "failure"

            cases = [
                ("missing combined CI", None, 1, "retrieve_combined_result"),
                ("failed combined CI", failed, 1, "inspect_combined_failure"),
                ("passed CI", passed, 0, "request_human_review"),
                ("missing source CI", passed, 1, "check_branch_evidence"),
            ]
            for label, packet, exit_code, next_step in cases:
                with self.subTest(label=label):
                    if label == "missing source CI":
                        self.spec["changes"][0].pop("packet")
                        manifest.write_text(json.dumps(self.spec))
                    args = command.copy()
                    if packet is not None:
                        proof.write_text(json.dumps(packet))
                        args.extend(["--combined-ci", proof])
                    result = subprocess.run(args, capture_output=True, text=True)
                    self.assertEqual(json.loads(result.stdout)["next_step"], next_step)
                    self.assertEqual(result.returncode, exit_code, result.stderr)

    def test_browser_example(self):
        html = (Path(__file__).parent/"docs/index.html").read_text()
        team = json.loads(html.split("const data=",1)[1].split(";\n",1)[0])["team"]
        self.assertEqual(team, demo.walkthrough())
        self.assertEqual(team["conflict"]["changes"][1]["files"],["guide.md"])
        self.assertEqual(team["stale"]["changes"][1]["ci"],"Unknown")
        self.assertEqual(team["pending"]["combined"],"Unknown")
        self.assertEqual(team["checked"]["step"],"request_human_review")
