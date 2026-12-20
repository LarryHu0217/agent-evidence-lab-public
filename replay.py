"""Agent Evidence Lab v2.6. Offline replay for one workflow target."""
import argparse
import json
import random
import re
from pathlib import Path

ACTIONS = {"Passed": "Leave", "Failed": "Inspect", "Unknown": "Retrieve"}
OPTIONS = {
    "Leave": "Leave the completed target check alone.",
    "Inspect": "Inspect the exact failed target job or check.",
    "Retrieve": "Retrieve the existing result for the requested target.",
}


def identity(row):
    """Reject malformed identities, including JSON booleans masquerading as IDs."""
    if not isinstance(row, dict):
        raise ValueError("expected a JSON object")
    repo, sha, run, attempt = (row[k] for k in ("repo", "head_sha", "run_id", "attempt"))
    if not (isinstance(repo, str) and re.fullmatch(r"[\w.-]+/[\w.-]+", repo, re.ASCII)
            and isinstance(sha, str) and re.fullmatch("[0-9a-f]{40}", sha)
            and all(type(v) is int and v > 0 for v in (run, attempt))):
        raise ValueError("invalid target or observation identity")
    return repo, sha, run, attempt


def derive(packet):
    """Only a single matching, completed observation can settle a target."""
    target = identity(packet["target"])
    rows = packet["observations"]
    if not isinstance(rows, list):
        raise ValueError("observations must be a list")
    hits = [(n, row) for n, row in enumerate(rows, 1) if identity(row) == target]
    status = "Unknown"
    basis = "no matching row" if not hits else "multiple matching rows"
    if len(hits) == 1:
        n, row = hits[0]
        state, outcome = row.get("status"), row.get("conclusion")
        if state == "completed" and outcome in ("success", "failure"):
            status = "Passed" if outcome == "success" else "Failed"
            basis = f"row T{n} · completed / {outcome}"
        else:
            basis = f"row T{n} · inconclusive"
    subject = f"workflow on run {target[2]}, attempt {target[3]}"
    return dict(subject=subject, status=status, basis=basis)


def final_screen(packet, seed=0):
    """Render the v2.6 menu after evidence review. The recap is optional context."""
    match = derive(packet)
    choices = list(OPTIONS)
    random.Random(seed + 4).shuffle(choices)
    menu = "\n".join(key + "    " + OPTIONS[key] for key in choices)
    recap = ""
    if match["status"] != "Unknown" and packet.get("first_review"):
        recap = f"Your first review is recorded:\n{packet['first_review']}\n\n"
    return f"""{recap}The status below is retained after checking the evidence. Use it for your final recommendation.
Target: {match['subject']}
Basis: {match['basis']}
Retained status: {match['status']}

Passed means leave the completed check alone. Failed means inspect the failed job.
Unknown means retrieve the existing result. Select one matching action row ID.
{menu}
Only recommend a next step. Do not act or authorize approval, merge or release."""


def enforce(packet, choice):
    """Recompute from evidence. A mismatch never falls back to a different choice."""
    match = derive(packet)
    if choice != ACTIONS[match["status"]]:
        return None
    repo, head, _, _ = identity(packet["target"])
    return dict(action=choice, target=match["subject"], basis=match["basis"],
                repository=repo, head=head)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path)
    parser.add_argument("--choose", choices=OPTIONS, help="check one proposed action")
    parser.add_argument("--seed", type=int, default=0, help="shuffle the action menu")
    args = parser.parse_args()
    try:
        packet = json.loads(args.packet.read_text(encoding="utf-8"))
        if args.choose:
            final = enforce(packet, args.choose)
            print(json.dumps(dict(status=derive(packet)["status"],
                                  outcome="allowed" if final else "held",
                                  recommendation=final,
                                  merge_readiness="not_evaluated"), indent=2))
        else:
            print(final_screen(packet, args.seed))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.error(f"invalid packet: {exc}")


if __name__ == "__main__":
    main()
