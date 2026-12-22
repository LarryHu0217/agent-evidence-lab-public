"""Read exact GitHub branch tips through an injected JSON GET function."""
import re
from urllib.parse import quote

from merge_plan import git, ref_name


def _valid_sha(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{40}", value) and value != "0" * 40


def branch_name(value):
    ref = ref_name(value)
    if ref.startswith("refs/remotes/origin/"):
        name = ref.removeprefix("refs/remotes/origin/")
    elif ref.startswith("refs/heads/") and not value.startswith("origin/"):
        name = ref.removeprefix("refs/heads/")
    else:
        raise ValueError("specify a local branch or refs/remotes/origin/ branch")
    if name in ("HEAD", "@") or name.startswith("-"):
        raise ValueError(f"ambiguous branch: {value}")
    git(".", "check-ref-format", ref)
    return name


def snapshot(get, project, branches):
    """Map each original input ref to its exact commit on GitHub."""
    if (not isinstance(project, str) or not re.fullmatch(r"[A-Za-z0-9-]+/[\w.-]+", project, re.ASCII)
            or project.split("/")[1] in (".", "..")):
        raise ValueError("expected owner/name")
    if isinstance(branches, str) or branches is None:
        raise ValueError("expected a collection of branch names")
    sources = {}
    for branch in branches:
        name = branch_name(branch)
        if name in sources:
            raise ValueError(f"duplicate GitHub branch: {name}")
        sources[name] = branch
    if not sources:
        raise ValueError("no branches to check")

    heads = {}
    for name, branch in sources.items():
        data = get(f"repos/{project}/git/ref/heads/{quote(name, safe='/')}")
        if not isinstance(data, dict) or data.get("ref") != "refs/heads/" + name:
            raise ValueError(f"GitHub did not return the exact branch: {branch}")
        obj = data.get("object")
        if not isinstance(obj, dict) or obj.get("type") != "commit" or not _valid_sha(obj.get("sha")):
            raise ValueError(f"invalid GitHub commit for {branch}")
        heads[branch] = obj["sha"]
    return heads


def check_heads(snapshot_dict, expected_dict):
    """Require the same input refs and commits as a local or earlier snapshot."""
    if (not isinstance(snapshot_dict, dict) or not isinstance(expected_dict, dict)
            or not expected_dict or snapshot_dict.keys() != expected_dict.keys()):
        raise ValueError("GitHub branch set differs from the expected branches")
    for branch, sha in expected_dict.items():
        if not _valid_sha(sha) or snapshot_dict[branch] != sha:
            raise ValueError(f"GitHub head changed or differs from the expected commit: {branch}")
