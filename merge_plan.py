"""Rehearse a team integration using Git trees, without checking out any branch."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

import replay


def git(repo, *args, stdin=None, ok=(0,), env=None):
    if env is None:
        env = {k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1")
    p = subprocess.run(["git", "-C", str(repo), *args], input=stdin or b"",
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
    if p.returncode not in ok:
        raise ValueError(p.stderr.decode(errors="replace").strip() or f"Git failed on {args[0]}")
    return p


def read(repo, *args):
    return git(repo, *args).stdout.decode().strip()


def ref_name(value):
    if not isinstance(value, str) or not value:
        raise ValueError("expected a branch name")
    if value.startswith("refs/"):
        if not value.startswith(("refs/heads/", "refs/remotes/")):
            raise ValueError("use a local branch or a remote-tracking branch")
        return value
    return "refs/heads/" + value


def resolve(repo, ref):
    git(repo, "check-ref-format", ref)
    if git(repo, "symbolic-ref", "-q", ref, ok=(0, 1)).returncode == 0:
        raise ValueError(f"symbolic branch is not a fixed source: {ref}")
    sha = read(repo, "show-ref", "--verify", "--hash", ref)
    if read(repo, "cat-file", "-t", sha) != "commit":
        raise ValueError(f"expected a commit at {ref}")
    return sha


def ci_result(packet, project, head):
    if packet is None:
        return {"status": "Unknown", "basis": "no packet supplied"}
    match = replay.derive(packet)
    name, sha, _, _ = replay.identity(packet["target"])
    if name != project or head != sha:
        return {"status": "Unknown", "basis": "packet belongs to a different project or commit"}
    return match


def inputs(repo, spec):
    if not isinstance(spec, dict) or not isinstance(spec.get("changes"), list) or len(spec["changes"]) < 2:
        raise ValueError("provide at least two changes")
    base = ref_name(spec.get("base", "main"))
    refs = {base: resolve(repo, base)}
    changes = []
    for item in spec["changes"]:
        if not isinstance(item, dict) or not {"owner", "agent", "branch"} <= item.keys():
            raise ValueError("each change needs owner, agent and branch")
        labels = [item["owner"], item["agent"]]
        if not all(isinstance(x, str) and x.strip() and x.isprintable() for x in labels):
            raise ValueError("owner and agent must be nonempty printable names")
        branch = ref_name(item["branch"])
        if branch in refs:
            raise ValueError("duplicate change or base branch")
        head = resolve(repo, branch)
        if head in list(refs.values())[1:]:
            raise ValueError("two branches point at the same change")
        refs[branch] = head
        ci = ci_result(item.get("packet"), spec.get("project"), head)
        changes.append(dict(owner=item["owner"], agent=item["agent"], branch=branch, head=head, ci=ci))
    return base, refs, changes


def rehearse(repo, spec, prepare=None, expect=None):
    """Build a sequence of two-parent merges. Only an explicit prepare creates a local ref."""
    repo = Path(repo).resolve()
    if (prepare is None) != (expect is None):
        raise ValueError("use --prepare and --expect together")
    if prepare is not None and (not prepare or not prepare.startswith("integration/")):
        raise ValueError("choose a new branch under integration/")
    base, refs, changes = inputs(repo, spec)
    plan = dict(project=spec.get("project"), base=base, base_sha=refs[base], changes=changes)
    key = hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()
    if prepare and key != expect:
        raise ValueError("the plan or a branch changed, run the preview again")
    if prepare:
        destination = ref_name(prepare)
        git(repo, "check-ref-format", destination)
        if (git(repo, "show-ref", "--verify", "--quiet", destination, ok=(0, 1)).returncode == 0
                or git(repo, "symbolic-ref", "-q", destination, ok=(0, 1)).returncode == 0):
            raise ValueError("destination already exists")
        # Reject a conflicting plan before writing objects to the team clone.
        preview = rehearse(repo, spec)
        if preview["plan_id"] != key or preview["outcome"] != "clean":
            raise ValueError("no clean integration to prepare")
    if read(repo, "rev-parse", "--is-shallow-repository") == "true":
        raise ValueError("use a full clone so Git can find merge bases")
    plan.update(plan_id=key, outcome="clean", merge_readiness="not_evaluated",
                combined_ci="Unknown", prepared=None)
    objects = Path(read(repo, "rev-parse", "--path-format=absolute", "--git-path", "objects"))
    with tempfile.TemporaryDirectory(prefix="agent-evidence-") as temp:
        env = {k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_NO_REPLACE_OBJECTS="1")
        fmt = read(repo, "rev-parse", "--show-object-format")
        git(temp, "init", "--bare", "--template=", "--object-format="+fmt, env=env)
        if prepare:
            # Only prepare writes objects to the source repo. No ref moves before the final transaction.
            env["GIT_OBJECT_DIRECTORY"] = str(objects)
            for role in ("AUTHOR", "COMMITTER"):
                identity = read(repo, "var", "GIT_"+role+"_IDENT")
                name, email = re.fullmatch(r"(.*) <([^>]+)> \d+ [+-]\d+", identity).groups()
                env["GIT_"+role+"_NAME"] = name
                env["GIT_"+role+"_EMAIL"] = email
        else:
            if "\n" in str(objects):
                raise ValueError("unsupported object directory")
            (Path(temp)/"objects/info/alternates").write_text(str(objects)+"\n", encoding="utf-8")
            env.update(GIT_AUTHOR_NAME="Preview", GIT_COMMITTER_NAME="Preview",
                       GIT_AUTHOR_EMAIL="preview@example.invalid", GIT_COMMITTER_EMAIL="preview@example.invalid")

        def local(*args, **kw):
            return git(temp, *args, env=env, **kw)

        tip = refs[base]
        for change in changes:
            if plan["outcome"] != "clean":
                change["result"] = "not_checked"
                continue
            head = change["head"]
            if local("merge-base", "--is-ancestor", head, tip, ok=(0,1)).returncode == 0:
                change["result"] = "already_included"
                continue
            merged = local("merge-tree", "--write-tree", "--name-only", "-z", tip, head, ok=(0,1))
            tree, *fields = merged.stdout.split(b"\0")
            if merged.returncode:
                change["result"] = plan["outcome"] = "conflict"
                change["conflicts"] = [os.fsdecode(f) for f in fields[:fields.index(b"")]]
                continue
            change["result"] = "clean"
            change["tree"] = tree.decode()
            message = "Integrate " + change["branch"] + " for review"
            tip = local("commit-tree", change["tree"], "-p", tip, "-p", head,
                        "-m", message).stdout.decode().strip()
        if plan["outcome"] == "clean":
            plan["tree"] = local("rev-parse", tip+"^{tree}").stdout.decode().strip()
            if tip == refs[base]:
                plan["outcome"] = "already_included"
        if prepare:
            if plan["outcome"] != "clean" or plan["changes"] != preview["changes"]:
                raise ValueError("integration differs from preview")
            commands = [f"verify {ref} {sha}" for ref,sha in refs.items()]
            commands.append(f"create {destination} {tip}")
            git(repo, "update-ref", "--no-deref", "--stdin", stdin=("\n".join(commands)+"\n").encode())
            plan["prepared"] = dict(branch=destination, head=tip)
    plan["next_step"] = {
        "clean": "check_combined_commit" if prepare else "prepare_integration_branch",
        "conflict": "resolve_conflict_and_preview_again",
        "already_included": "nothing_to_integrate",
    }[plan["outcome"]]
    return plan


def check_candidate(repo, spec, branch, packet):
    """Check the exact candidate against current base, ordered source parents and CI."""
    if not branch.startswith("integration/"):
        raise ValueError("expected an integration/ branch")
    plan = rehearse(repo, spec)
    if plan["outcome"] != "clean":
        raise ValueError("the current branches no longer form a clean plan")
    ref = ref_name(branch)
    head = resolve(repo, ref)
    if read(repo, "rev-parse", head+"^{tree}") != plan["tree"]:
        raise ValueError("candidate content differs from the current plan")
    tip = head
    for change in reversed(plan["changes"]):
        if change["result"] != "clean":
            continue
        tree, *parents = read(repo, "show", "-s", "--format=%T %P", tip).split()
        if len(parents) != 2 or parents[1] != change["head"]:
            raise ValueError("candidate does not contain the planned source heads in order")
        if tree != change["tree"]:
            raise ValueError(f"candidate intermediate tree differs after {change['branch']}")
        tip = parents[0]
    if tip != plan["base_sha"]:
        raise ValueError("base moved since preparation")
    ci = ci_result(packet, plan["project"], head)
    plan.update(prepared=dict(branch=ref, head=head), combined_ci=ci["status"], combined_basis=ci["basis"])
    if ci["status"] != "Passed":
        plan["next_step"] = "inspect_combined_failure" if ci["status"] == "Failed" else "retrieve_combined_result"
    elif any(c["ci"]["status"] != "Passed" for c in plan["changes"]):
        plan["next_step"] = "check_branch_evidence"
    else:
        plan["next_step"] = "request_human_review"
    snapshots = {c["branch"]: c["head"] for c in plan["changes"]}
    snapshots.update({ref:head, plan["base"]:plan["base_sha"]})
    if any(resolve(repo, name) != sha for name, sha in snapshots.items()):
        raise ValueError("a branch changed while checking this candidate")
    return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--prepare", metavar="integration/NAME")
    mode.add_argument("--candidate", metavar="integration/NAME")
    parser.add_argument("--combined-ci", type=Path)
    parser.add_argument("--expect", metavar="PLAN_ID")
    args = parser.parse_args()
    try:
        spec = json.loads(args.manifest.read_text(encoding="utf-8"))
        if args.candidate is not None:
            if args.expect:
                parser.error("--expect applies only to --prepare")
            packet = json.loads(args.combined_ci.read_text(encoding="utf-8")) if args.combined_ci else None
            result = check_candidate(args.repo, spec, args.candidate, packet)
        else:
            if args.combined_ci:
                parser.error("--combined-ci requires --candidate")
            result = rehearse(args.repo, spec, args.prepare, args.expect)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    candidate_held = (args.candidate is not None
                      and result["next_step"] != "request_human_review")
    if result["outcome"] == "conflict" or candidate_held:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
