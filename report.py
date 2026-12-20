"""Rebuild an offline, aggregate-only dashboard."""
import argparse
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "reports"
FIELDS = "panel sample format version N strict action false_clear detour unavailable matched unknown retrieved".split()


def render():
    with (ROOT / "panels.csv").open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != FIELDS:
            raise ValueError("unexpected column names")
        rows = list(reader)
    for row in rows:
        if (set(row) != set(FIELDS)
                or not all(re.fullmatch(r"v[0-9]+\.[0-9]+", row[k]) for k in ("panel", "version"))
                or row["sample"] not in ("Assigned", "Complete")
                or row["format"] not in ("Both formats", "Raw", "Guided")):
            raise ValueError("invalid selection")
        for k in FIELDS[4:]:
            if k in FIELDS[-3:] and row["panel"] not in ("v2.6", "v2.7"):
                if row[k] != "":
                    raise ValueError("unexpected final selection")
                row[k] = None
                continue
            row[k] = int(row[k])
            if not 0 <= row[k] <= row["N"] <= 36:
                raise ValueError("count out of range")
        if row["panel"] in ("v2.6", "v2.7") and row["retrieved"] > min(row["unknown"], row["matched"]):
            raise ValueError("inconsistent retrieval count")
    template = (ROOT / "template.html").read_text(encoding="utf-8")
    return template.replace("@@DATA@@", json.dumps(rows, separators=(",", ":")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    target = ROOT / "dashboard.html"
    page = render().encode()
    if args.check:
        if not target.is_file() or target.read_bytes() != page:
            raise SystemExit("Dashboard is stale. Run python3 report.py")
    else:
        target.write_bytes(page)
