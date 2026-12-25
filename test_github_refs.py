import unittest
from unittest.mock import Mock, call

from github_refs import branch_name, check_heads, snapshot

PROJECT = "example/atlas.qa"
BASE = "a" * 40
TIP = "b" * 40


def response(name="main", sha=BASE):
    return {"ref": "refs/heads/" + name, "object": {"type": "commit", "sha": sha}}


class GitHubRefsTest(unittest.TestCase):
    def test_branch_name(self):
        for value in ("team/x", "refs/heads/team/x", "refs/remotes/origin/team/x"):
            self.assertEqual(branch_name(value), "team/x")


    def test_exact_refs_and_escaping(self):
        get = Mock(side_effect=[response(), response("team/one#%+", TIP), response("team/二", TIP)])
        refs = ["main", "refs/heads/team/one#%+", "refs/remotes/origin/team/二"]
        heads = snapshot(get, PROJECT, refs)
        self.assertEqual(heads, dict(zip(refs, [BASE, TIP, TIP])))
        prefix = "repos/example/atlas.qa/git/ref/heads/"
        self.assertEqual(get.call_args_list, [call(prefix + name) for name in
                                             ("main", "team/one%23%25%2B", "team/%E4%BA%8C")])

    def test_bad_inputs_fail_before_get(self):
        get = Mock()
        for project in (None, "../atlas", "org/..", "org/a/b", "org/a?x", "org/a%23", "org/"):
            with self.subTest(project=project), self.assertRaises(ValueError):
                snapshot(get, project, ["main"])
        for branch in ("main", "refs/heads/main", "refs/remotes/origin/main", "origin/main",
                       "refs/tags/v1", "refs/remotes/fork/x", "refs/remotes/origin/HEAD",
                       "x..y", "x//y", "x.lock", "-bad", "", None):
            with self.subTest(branch=branch), self.assertRaises(ValueError):
                snapshot(get, PROJECT, ["main", branch])
        for refs in ([], None, "main"):
            with self.assertRaises(ValueError):
                snapshot(get, PROJECT, refs)
        get.assert_not_called()

    def test_missing_or_ambiguous_response(self):
        with self.assertRaisesRegex(ValueError, "not found"):
            snapshot(Mock(side_effect=ValueError("not found")), PROJECT, ["main"])
        for data in (None, {}, [response()], response("main-old"), {"ref": "refs/heads/main"},
                     dict(response(), object={"sha": BASE, "type": "tag"})):
            with self.subTest(data=data), self.assertRaises(ValueError):
                snapshot(Mock(return_value=data), PROJECT, ["main"])
        for sha in (None, 1, BASE.upper(), BASE[:-1], "g" * 40, "0" * 40):
            with self.subTest(sha=sha), self.assertRaises(ValueError):
                snapshot(Mock(return_value=response(sha=sha)), PROJECT, ["main"])

    def test_stale_base_or_contributor(self):
        expected = {"main": BASE, "team/one": TIP}
        self.assertIsNone(check_heads(expected.copy(), expected))
        for branch in expected:
            with self.subTest(branch=branch), self.assertRaisesRegex(ValueError, branch):
                check_heads({**expected, branch: "c" * 40}, expected)
        for actual in ({"main": BASE}, {**expected, "extra": TIP}, None):
            with self.assertRaises(ValueError):
                check_heads(actual, expected)
