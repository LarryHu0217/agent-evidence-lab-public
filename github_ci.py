"""Read one exact push workflow and required job through a supplied JSON getter."""

import replay


class _Unknown(ValueError):
    """No definitive CI result from this snapshot."""


def _page(data, key):
    # A partial page cannot establish uniqueness.
    rows, count = data[key], data["total_count"]
    if (type(count) is not int or not isinstance(rows, list) or len(rows) != count
            or count > 100 or not all(isinstance(row, dict) for row in rows)):
        raise _Unknown(f"incomplete or invalid {key} page")
    return rows


def _outcome(row, label):
    if row.get("status") != "completed" or row.get("conclusion") not in ("success", "failure"):
        raise _Unknown(f"{label} is incomplete or inconclusive")
    return row["conclusion"]


def _run(data, project, branch, sha, workflow):
    matches = []
    for row in _page(data, "workflow_runs"):
        if not all(isinstance(row[k], str) and row[k] for k in ("path", "head_branch")):
            raise _Unknown("invalid workflow path or branch")
        if (row["repository"]["full_name"] == row["head_repository"]["full_name"] == project
                and row["event"] == "push" and row["head_sha"] == sha
                and row["path"] == workflow and row["head_branch"] == branch):
            matches.append(row)
    if len(matches) != 1:
        raise _Unknown("expected exactly one matching push workflow run")
    row = matches[0]
    target = dict(repo=project, head_sha=sha, run_id=row["id"], attempt=row["run_attempt"])
    replay.identity(target)
    return target, _outcome(row, "workflow")


def _job(data, target, branch, job):
    matches = []
    for row in _page(data, "jobs"):
        if not isinstance(row["name"], str) or not row["name"]:
            raise _Unknown("invalid job name")
        if row["name"] == job:
            matches.append(row)
    if len(matches) != 1:
        raise _Unknown("expected exactly one matching job")
    row = matches[0]
    observed = dict(repo=target["repo"], head_sha=row["head_sha"],
                    run_id=row["run_id"], attempt=row["run_attempt"])
    if replay.identity(observed) != replay.identity(target) or row.get("head_branch", branch) != branch:
        raise _Unknown("job belongs to another run, attempt or head")
    return _outcome(row, "job")


def collect(get, project, branch, sha, workflow, job):
    """Return (replay packet or None, reason). get(relative_endpoint) returns JSON.

    The caller supplies validated identifiers. Both results must be definitive.
    Re-read the list to detect a rerun or second matching run during collection.
    """
    root = f"repos/{project}/actions/runs"
    runs = f"{root}?head_sha={sha}&event=push&per_page=100"
    try:
        target, run_result = _run(get(runs), project, branch, sha, workflow)
        jobs = f"{root}/{target['run_id']}/attempts/{target['attempt']}/jobs?per_page=100"
        job_result = _job(get(jobs), target, branch, job)
        if _run(get(runs), project, branch, sha, workflow) != (target, run_result):
            raise _Unknown("workflow changed during collection")
    except _Unknown as exc:
        return None, str(exc)
    except (ValueError, KeyError, TypeError, OSError):
        # Never echo raw API errors, which may include private request details.
        return None, "could not retrieve or validate GitHub Actions metadata"

    conclusion = "success" if run_result == job_result == "success" else "failure"
    row = dict(target, status="completed", conclusion=conclusion)
    source = dict(branch=branch, workflow=workflow, workflow_conclusion=run_result,
                  job=job, job_conclusion=job_result)
    return dict(target=target, observations=[row], source=source), f"workflow {run_result}, job {job_result}"
