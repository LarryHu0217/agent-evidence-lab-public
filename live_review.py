"""Compare local branches to github.com and collect exact push CI for a team plan."""
import argparse
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

import github_refs
import merge_plan

WORKFLOW = ".github/workflows/team-ci.yml"
JOB = "Verify"


def get(endpoint):
    """Read a single JSON response. Never print CLI diagnostics, headers or tokens."""
    try:
        result = subprocess.run(
            ["gh", "api", "--hostname", "github.com", "--method", "GET", endpoint],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=30, check=True, env=dict(os.environ, GH_PROMPT_DISABLED="1"))
        return json.loads(result.stdout)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise ValueError("GitHub read failed. Check gh auth status, access, refs and API limits.") from exc


def read_check(fetch, collect, project, ref, head, workflow, job):
    branch = github_refs.branch_name(ref)
    packet, reason = collect(fetch, project, branch, head, workflow, job)
    check = merge_plan.ci_result(packet, project, head)
    summary = dict(branch=branch, head=head, status=check["status"], reason=reason)
    if packet is not None:
        target = packet["target"]
        summary.update(run_id=target["run_id"], attempt=target["attempt"],
                       url=f"https://github.com/{project}/actions/runs/{target['run_id']}/attempts/{target['attempt']}")
    return packet, summary


def review(repo, spec, fetch, collect, *, workflow=WORKFLOW, job=JOB,
           candidate=None, prepare=None, expect=None):
    """Read only the heads named in the manifest. Ignore any hand-written CI evidence."""
    if not re.fullmatch(r"\.github/workflows/[A-Za-z0-9_-][A-Za-z0-9_.-]*\.ya?ml", workflow):
        raise ValueError("use a workflow file path under .github/workflows/")
    if not job.strip() or not job.isprintable():
        raise ValueError("choose an exact job name")
    spec = deepcopy(spec)
    if not isinstance(spec, dict) or not isinstance(spec.get("changes"), list):
        raise ValueError("expected a team manifest")
    for change in spec["changes"]:
        if isinstance(change, dict):
            change.pop("packet", None)
    project = spec["project"]
    _, heads, changes = merge_plan.inputs(repo, spec)
    if candidate is not None:
        if not candidate.startswith("integration/"):
            raise ValueError("expected an integration/ branch")
        ref = merge_plan.ref_name(candidate)
        if ref in heads:
            raise ValueError("candidate must be separate from all inputs")
        heads[ref] = merge_plan.resolve(repo, ref)

    def verify():
        github_refs.check_heads(github_refs.snapshot(fetch, project, heads), heads)
        github_refs.check_heads({key: merge_plan.resolve(repo, key) for key in heads}, heads)

    verify()
    if collect is None:
        return dict(project=project, heads=heads, merge_readiness="not_evaluated",
                    next_step="collect_ci")
    evidence_by_ref = {}

    def evidence(name):
        packet, row = read_check(fetch, collect, project, name, heads[name], workflow, job)
        evidence_by_ref[name] = row
        return packet

    for change, source in zip(spec["changes"], changes):
        change["packet"] = evidence(source["branch"])
    if candidate is not None:
        result = merge_plan.check_candidate(repo, spec, candidate, evidence(ref))
    else:
        result = merge_plan.rehearse(repo, spec)
    checks = list(evidence_by_ref.values())
    passed = all(c["status"] == "Passed" for c in checks)
    if passed:
        # A rerun can start after the collector's per-branch check without moving
        # any ref. Revisit the oldest result last, including the candidate.
        for name in reversed(evidence_by_ref):
            previous = evidence_by_ref[name]
            _, current = read_check(fetch, collect, project, name, heads[name], workflow, job)
            if current != previous:
                raise ValueError(f"CI changed or became unavailable for {name}, retry the review")
    verify()
    # Bind the preview to the selected policy as well as the run IDs and heads.
    selection = [result["plan_id"], workflow, job, checks]
    live_id = hashlib.sha256(json.dumps(selection, sort_keys=True).encode()).hexdigest()
    if prepare is not None:
        if not passed:
            raise ValueError("all source checks must pass before live preparation")
        if expect != live_id:
            raise ValueError("live plan changed, run a new preview")
        result = merge_plan.rehearse(repo, spec, prepare, result["plan_id"])
    elif not candidate and result["outcome"] == "clean" and not passed:
        result["next_step"] = "check_branch_evidence"
    result["plan_id"] = live_id
    result["github"] = dict(workflow=workflow, job=job, event="push", checks=checks)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--workflow", default=WORKFLOW)
    parser.add_argument("--job", default=JOB)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--refs-only", action="store_true")
    mode.add_argument("--prepare", metavar="integration/NAME")
    mode.add_argument("--candidate", metavar="integration/NAME")
    parser.add_argument("--expect", metavar="PLAN_ID")
    args = parser.parse_args()
    if (args.prepare is None) != (args.expect is None):
        parser.error("use --prepare and --expect together")
    try:
        collect = None
        if not args.refs_only:
            from github_ci import collect
        spec = json.loads(args.manifest.read_text(encoding="utf-8"))
        result = review(args.repo, spec, get, collect, workflow=args.workflow, job=args.job,
                        prepare=args.prepare, expect=args.expect, candidate=args.candidate)
    except (OSError, ImportError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    if result["next_step"] not in ("collect_ci", "request_human_review",
                                   "prepare_integration_branch", "check_combined_commit"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
