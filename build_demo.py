"""Build the self-contained GitHub Pages demo from public inputs only."""
import argparse
import csv
import json
from pathlib import Path

import replay
import report
import team_demo

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "docs/index.html"


def scenarios():
    packet = json.loads((ROOT / "demo/atlas.json").read_text(encoding="utf-8"))
    repo, head, requested, attempt = replay.identity(packet["target"])
    ids = [replay.identity(row) for row in packet["observations"]]
    runs = [item[2] for item in ids] + [requested]
    if (runs != [728, 729, 730] or
            any((r, h, a) != (repo, head, attempt) for r, h, _, a in ids)):
        raise ValueError("Atlas requires two neighboring runs and a missing target")
    cases = []
    for run in runs:
        variant = dict(packet, target=dict(packet["target"], run_id=run))
        match = replay.derive(variant)
        allowed, = [k for k in replay.OPTIONS if replay.enforce(variant, k)]
        cases.append(dict(run=run, status=match["status"], allowed=allowed))
    if [c["status"] for c in cases] != ["Failed", "Passed", "Unknown"]:
        raise ValueError("Atlas example no longer matches the walkthrough")
    return dict(repo=repo, commit=head[:7], attempt=attempt, target=requested, cases=cases)


def order_results():
    with (report.ROOT / "targets45.csv").open(encoding="utf-8", newline="") as f:
        rows = [dict(panel="v4.5", version="v4.5", sample=r["sample"], format=r["format"],
                     first_listed=int(r["first_listed"]), revised=int(r["revised"]),
                     N=36 if r["format"]=="Both formats" else 18)
                for r in csv.DictReader(f) if r["version"]=="v4.5"]
    report.attach_order_replay(rows)
    full, = [r for r in rows if r["sample"]=="Assigned" and r["format"]=="Both formats"]
    results = dict(zip(("same", "both", "text", "schema"), full["orderReplay"]))
    # The graphic shows two equal streams, each moving entirely or staying put.
    # Do not silently reuse the illustration if a different study is supplied.
    for mode, counts in results.items():
        switches = 18 if mode in ("text", "both") else 0
        if (counts["keep"], counts["revise"], counts["text_first"],
                counts["to_revise"], counts["to_keep"]) != (18, 18, 36, switches, switches):
            raise ValueError("Order data differs from the published figure")
    return results


def render():
    data = dict(atlas=scenarios(), replay=order_results(), team=team_demo.walkthrough())
    template = (ROOT / "demo/template.html").read_text(encoding="utf-8")
    if template.count("@@DEMO@@") != 1:
        raise ValueError("Expected one demo data slot")
    return template.replace("@@DEMO@@", json.dumps(data, separators=(",", ":")).replace("<", "\\u003c"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    content = render().encode()
    if parser.parse_args().check:
        if not OUTPUT.exists() or OUTPUT.read_bytes() != content:
            raise SystemExit("Rebuild the browser demo with python3 build_demo.py")
    else:
        OUTPUT.parent.mkdir(exist_ok=True)
        OUTPUT.write_bytes(content)
