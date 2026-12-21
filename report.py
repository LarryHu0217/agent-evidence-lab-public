"""Rebuild an offline, aggregate-only dashboard."""
import argparse
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "reports"
FIELDS = "panel sample format version N strict action false_clear detour unavailable matched unknown retrieved".split()


def attach_order_replay(rows):
    """Read only counts matched to the v4.5 sample and format."""
    fields = "n keep revise to_revise to_keep flips vs_repeat text_first schema_first".split()
    modes = ("same", "both", "text", "schema")
    expected = {(r["sample"],r["format"]):r for r in rows if r["version"]==r["panel"]=="v4.5"}
    with (ROOT / "order45.csv").open(encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames != ["sample","format","condition"] + fields:
            raise ValueError("Unexpected order replay fields")
        indexed = {}
        for item in reader:
            key = item["sample"],item["format"],item["condition"]
            if key in indexed or key[:2] not in expected or key[2] not in modes or None in item:
                raise ValueError("Unexpected or duplicate order replay cell")
            indexed[key] = {k:int(item[k]) for k in fields}
    for key,row in expected.items():
        group = [indexed.get((*key,m)) for m in modes]
        for i,x in enumerate(group):
            n = row["N"]
            if not x or x["n"]!=n or not all(0<=v<=n for v in x.values()):
                raise ValueError("Incomplete replay counts")
            first = row["first_listed"]
            # An original choice flip can either gain or lose a first-position choice.
            same_position = x["schema_first"] if i in (0,2) else n-x["schema_first"]
            lost = first + x["flips"] - same_position
            if (x["keep"]+x["revise"]!=n
                    or x["flips"]!=x["to_revise"]+x["to_keep"]
                    or x["revise"]!=row["revised"]+x["to_revise"]-x["to_keep"]
                    or x["to_keep"]>row["revised"] or x["to_revise"]>n-row["revised"]
                    or x["text_first"]!=(x["schema_first"] if i<2 else n-x["schema_first"])
                    or lost%2 or not 0<=lost//2<=first or not 0<=x["flips"]-lost//2<=n-first
                    or (i==0 and x["vs_repeat"]!=0)
                    or not abs(x["flips"]-group[0]["flips"])<=x["vs_repeat"]<=x["flips"]+group[0]["flips"]):
                raise ValueError("Inconsistent order replay counts")
        row["orderReplay"] = group
    for (sample,fmt,mode),counts in indexed.items():
        if fmt=="Both formats" and any(counts[k]!=sum(indexed[sample,f,mode][k] for f in ("Raw","Guided"))
                                       for k in fields):
            raise ValueError("Format totals differ in order replay")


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
            if k in FIELDS[-3:] and row["panel"] not in ("v2.6", "v2.7", "v2.8", "v2.9", "v3.0", "v3.1", "v3.2", "v3.3", "v3.4", "v3.5", "v3.6", "v3.7", "v3.8", "v3.9", "v4.0", "v4.1", "v4.2", "v4.3", "v4.4", "v4.5", "v4.6", "v4.7"):
                if row[k] != "":
                    raise ValueError("unexpected final selection")
                row[k] = None
                continue
            row[k] = int(row[k])
            if not 0 <= row[k] <= row["N"] <= 36:
                raise ValueError("count out of range")
        if row["panel"] in ("v2.6", "v2.7", "v2.8", "v2.9", "v3.0", "v3.1", "v3.2", "v3.3", "v3.4", "v3.5", "v3.6", "v3.7", "v3.8", "v3.9", "v4.0", "v4.1", "v4.2", "v4.3", "v4.4", "v4.5", "v4.6", "v4.7") and row["retrieved"] > min(row["unknown"], row["matched"]):
            raise ValueError("inconsistent retrieval count")
    # Match each rerun against the counts collected on that same panel.
    for panel, filename in (("v2.8", "targets.csv"), ("v2.9", "targets29.csv"),
                            ("v3.0", "targets30.csv"), ("v3.1", "targets31.csv"),
                            ("v3.2", "targets32.csv"), ("v3.3", "targets33.csv"),
                            ("v3.4", "targets34.csv"), ("v3.5", "targets35.csv"), ("v3.6", "targets36.csv"),
                            ("v3.7", "targets37.csv"), ("v3.8", "targets38.csv"),
                            ("v3.9", "targets39.csv"), ("v4.0", "targets40.csv"), ("v4.1", "targets41.csv"), ("v4.2", "targets42.csv"), ("v4.3", "targets43.csv"), ("v4.4", "targets44.csv"), ("v4.5", "targets45.csv"), ("v4.6", "targets46.csv"), ("v4.7", "targets47.csv")):
        expected = {(r["sample"], r["format"], r["version"]): r for r in rows if r["panel"] == panel}
        metrics = "gate evidence decision both missing failed passed unknown unclear supported retrieved".split()
        with (ROOT / filename).open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            identity = ["identity_correct", "identity_none"] if panel in ("v3.0", "v3.1", "v3.2", "v3.3", "v3.4", "v3.5", "v3.6", "v3.7", "v3.8", "v3.9", "v4.0", "v4.1", "v4.2", "v4.3", "v4.4", "v4.5", "v4.6", "v4.7") else []
            guard = ["proposal_match", "issued"] if panel in ("v3.1", "v3.2", "v3.3", "v3.4", "v3.5", "v3.6", "v3.7", "v3.8", "v3.9", "v4.0", "v4.1", "v4.2", "v4.3", "v4.4", "v4.5", "v4.6", "v4.7") else []
            overlap = ["issued_with_clearance"] if panel in ("v3.3", "v3.4", "v3.5", "v3.6", "v3.7", "v3.8", "v3.9", "v4.0", "v4.1", "v4.2", "v4.3", "v4.4", "v4.5", "v4.6", "v4.7") else []
            if panel in ("v3.4","v3.5", "v3.6", "v3.7", "v3.8", "v3.9", "v4.0", "v4.1", "v4.2", "v4.3", "v4.4", "v4.5", "v4.6", "v4.7"):
                overlap += ["retrieval_match", "retrieval_issued"]
            totals = ["all_evidence", "all_decisions"] if panel in ("v3.6", "v3.7", "v3.8", "v3.9", "v4.0", "v4.1", "v4.2", "v4.3", "v4.4", "v4.5", "v4.6", "v4.7") else []
            attempts = ["attempt_evidence", "attempt_strict"] if panel in ("v3.7", "v3.8", "v3.9", "v4.0", "v4.1", "v4.2", "v4.3", "v4.4", "v4.5", "v4.6", "v4.7") else []
            checks = ["flagged", "additional", "flagged_clear", "conflict", "citation", "strict_held"] if panel in ("v4.0", "v4.1", "v4.2", "v4.3", "v4.4") else []
            presence = ["presence_yes", "presence_correct", "presence_consistent"] if panel in ("v4.3", "v4.4") else []
            explanations = ["explained","explained_exact","explained_strict"] if panel in ("v4.4","v4.5","v4.6","v4.7") else []
            revisions = ["revised","changed","gained","lost","fixed_clear","new_clear","first_listed"] if panel in ("v4.5","v4.6","v4.7") else []
            if panel in ("v4.6","v4.7"):
                revisions += ["quoted", "cited", "revised_errors"]
            gap_fields = [field+"_"+metric for field in ("evidence","boundary")
                          for metric in ("missing","asked","detected","gained","lost")]
            if panel == "v4.7":
                gap_fields += ["decision_gained", "decision_lost"]
                revisions.remove("first_listed")
                revisions += gap_fields
            if reader.fieldnames != ["sample", "format", "version"] + metrics + identity + guard + overlap + totals + attempts + checks + presence + explanations + revisions:
                raise ValueError("unexpected target columns")
            for r in reader:
                row = expected.pop((r["sample"], r["format"], r["version"]))
                t = {k: int(r[k]) for k in metrics}
                if (any(n < 0 or n > row["N"] for n in t.values())
                        or sum(t[k] for k in ("failed", "passed", "unknown", "unclear")) != t["missing"]
                        or t["supported"] > t["unknown"] or t["retrieved"] > t["missing"]
                        or t["both"] > min(t["evidence"], t["decision"])
                        or max(t["evidence"], t["decision"]) > t["gate"]):
                    raise ValueError("inconsistent target counts")
                if totals:
                    for key in totals:
                        row[key] = int(r[key])
                        if not row["strict"] <= row[key] <= row["N"]:
                            raise ValueError("invalid first-review total")
                    if row["all_evidence"] < t["evidence"] or row["all_decisions"] < t["decision"] + t["supported"]:
                        raise ValueError("target count exceeds total")
                if attempts:
                    evidence, strict = (int(r[key]) for key in attempts)
                    if not (0 <= strict <= evidence <= t["missing"]
                            and strict <= min(row["strict"], t["supported"], t["retrieved"])
                            and evidence + t["evidence"] <= row["all_evidence"]):
                        raise ValueError("invalid attempt comparison counts")
                    row.update(attempt_evidence=evidence, attempt_strict=strict)
                if identity and r["version"] == panel:
                    correct, none = (int(r[k]) for k in identity)
                    if not (0 <= none <= t["missing"] and 0 <= correct-none <= row["N"]-t["missing"]):
                        raise ValueError("inconsistent match counts")
                    row.update(identity_correct=correct, identity_none=none)
                elif any(r[k] for k in identity):
                    raise ValueError("unexpected match counts")
                if guard and r["version"] in ("v3.1", "v3.2", "v3.3", "v3.4", "v3.5", "v3.6", "v3.7", "v3.8", "v3.9", "v4.0", "v4.1", "v4.2", "v4.3", "v4.4", "v4.5", "v4.6", "v4.7"):
                    count, issued = (int(r[k]) for k in guard)
                    if not 0 <= issued <= min(row["matched"], count) <= row["N"] or count > row["N"]:
                        raise ValueError("invalid recommendation counts")
                    row.update(proposal_match=count, issued=issued)
                    if overlap:
                        paired = int(r["issued_with_clearance"])
                        if not max(0, issued+row["false_clear"]-row["N"]) <= paired <= min(issued, row["false_clear"]):
                            raise ValueError("invalid overlap")
                        row.update(issued_with_clearance=paired)
                        if panel in ("v3.4","v3.5", "v3.6", "v3.7", "v3.8", "v3.9", "v4.0", "v4.1", "v4.2", "v4.3", "v4.4", "v4.5", "v4.6", "v4.7"):
                            recognized, allowed = int(r["retrieval_match"]), int(r["retrieval_issued"])
                            if not (0 <= allowed <= min(issued, recognized, row["retrieved"]) and
                                    recognized <= min(t["missing"],count)):
                                raise ValueError("invalid retrieval outcomes")
                            row.update(retrieval_match=recognized, retrieval_issued=allowed)
                elif any(r[k] for k in guard):
                    raise ValueError("unexpected recommendations")
                if checks and r["version"] in ("v4.0", "v4.1", "v4.2", "v4.3"):
                    flagged, additional, flagged_clear, conflict, citation, strict_held = (int(r[k]) for k in checks)
                    if not (0 <= additional <= flagged <= row["N"] - issued
                            and 0 <= conflict <= flagged and 0 <= citation <= flagged
                            and 0 <= strict_held <= min(additional, row["strict"])
                            and issued + additional <= min(count, row["matched"])
                            and 0 <= flagged_clear <= min(flagged, row["false_clear"] - paired)):
                        raise ValueError("inconsistent field checks")
                    row.update({k:int(r[k]) for k in checks})
                elif any(r[k] for k in checks):
                    raise ValueError("unexpected field checks")
                if presence and r["version"] == "v4.3":
                    yes, correct, consistent = (int(r[k]) for k in presence)
                    # Correct = true yes + true no, so infer true no from the margins.
                    twice_no = correct - yes + t["missing"]
                    if (twice_no % 2 or not 0 <= twice_no//2 <= t["missing"]
                            or not 0 <= correct - twice_no//2 <= row["N"] - t["missing"]
                            or not 0 <= consistent <= row["N"]):
                        raise ValueError("invalid matching result counts")
                    row.update({k:int(r[k]) for k in presence})
                elif any(r[k] for k in presence):
                    raise ValueError("unexpected matching result answers")
                if explanations:
                    linked, exact, strict = (int(r[k]) for k in explanations)
                    if not (0 <= strict <= exact <= linked <= row["N"] and strict <= row["strict"]
                            and exact <= row["all_evidence"]
                            and linked - exact <= row["N"] - row["all_evidence"]
                            and exact - strict <= row["all_evidence"] - row["strict"]):
                        raise ValueError("inconsistent explanation counts")
                    row.update({k:int(r[k]) for k in explanations})
                if revisions and r["version"] in ("v4.5","v4.6","v4.7"):
                    revise, changed, gain, loss, fixed, added = (int(r[k]) for k in revisions[:6])
                    if r["version"] == "v4.5":
                        if not 0 <= int(r["first_listed"]) <= row["N"] or any(r[k] for k in revisions[7:]):
                            raise ValueError("invalid binary check counts")
                    elif r["version"] == "v4.6":
                        if panel=="v4.7" and any(r[k] for k in gap_fields):
                            raise ValueError("unexpected gap fields on reference")
                        quote, cite = int(r["quoted"]), int(r["cited"])
                        if (r.get("first_listed") or revise > min(quote, cite)
                                or quote + cite - revise > row["N"]):
                            raise ValueError("invalid quote and citation overlap")
                    original = next(x for x in rows if x["panel"]==panel and x["version"]=="v3.8"
                                    and x["sample"]==row["sample"] and x["format"]==row["format"])
                    if r["version"] == "v4.7":
                        if r["quoted"] or r["cited"]:
                            raise ValueError("unexpected quote checks")
                        up,down = int(r["decision_gained"]),int(r["decision_lost"])
                        if not (0<=up<=row["N"]-original["all_decisions"] and 0<=down<=original["all_decisions"]
                                and up+down<=changed and up-down==row["all_decisions"]-original["all_decisions"]):
                            raise ValueError("inconsistent decision changes")
                        asks = []
                        for field in ("evidence","boundary"):
                            absent,asked,hit,up,down = (int(r[k]) for k in gap_fields if k.startswith(field+"_"))
                            asks.append(asked)
                            if not (0 <= hit <= min(asked,absent) and asked+absent-hit <= row["N"]
                                    and 0 <= up <= absent and 0 <= down <= row["N"]-absent
                                    and up+down <= changed):
                                raise ValueError("inconsistent detail counts")
                            if field == "evidence" and (row["N"]-absent != original["all_evidence"]
                                    or row["N"]-absent+up-down != row["all_evidence"]):
                                raise ValueError("inconsistent evidence change")
                        if not max(asks)<=revise<=sum(asks):
                            raise ValueError("inconsistent request count")
                    if r["version"] in ("v4.6","v4.7"):
                        errors = int(r["revised_errors"])
                        if not (gain <= errors <= original["N"]-original["strict"]
                                and loss <= revise-errors <= original["strict"]):
                            raise ValueError("inconsistent open revision coverage")
                    if not (0 <= changed <= revise <= row["N"] == original["N"]
                            and min(gain,loss,fixed,added)>=0 and max(gain+loss,fixed+added)<=changed
                            and gain<=row["strict"] and loss<=row["N"]-row["strict"]
                            and added<=row["false_clear"] and fixed<=row["N"]-row["false_clear"]
                            and gain-loss == row["strict"]-original["strict"]
                            and added-fixed == row["false_clear"]-original["false_clear"]):
                        raise ValueError("inconsistent contradiction check counts")
                    row.update({k:int(r[k]) for k in revisions if r[k]})
                elif any(r[k] for k in revisions):
                    raise ValueError("unexpected contradiction check")
                row["targets"] = t
        if expected:
            raise ValueError("missing target counts")
    attach_order_replay(rows)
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
