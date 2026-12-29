#!/usr/bin/env python3
"""Check characterization/rows.json and keep characterization/report.md in step.

    python3 -I verification/tools/check_characterization.py [--write] [ROOT]

rows.json must hold exactly one entry per id of spec/soc.rows.json, plus one
Fmax, area and power slot per ratified corner. Every entry either cites records
under verification/records/ (with the commit each was run at, matching its
provenance.json) or is `not_measured` with a reason. report.md is generated from
rows.json: --write regenerates it, and without --write any difference fails.
Stdlib only. Exit 1 on any error.
"""
import json
import sys
from pathlib import Path

CORNERS = ["ss_100C_1v60", "tt_025C_1v80", "ff_n40C_1v95"]
METRICS = {"fmax": "Signoff Fmax", "area": "Routed area", "power": "Power"}
# A figure needs a routed design behind it; these record kinds never have one.
PRE_ROUTE_KINDS = {"soc-synth", "soc-sta-preroute"}
ROUTED_STATES = {"post-route", "extracted"}
REPO_URL = "https://github.com/2AMLogic/sky130-riscv-soc/issues/"

HEADER = """\
# Characterization report — skeleton

<!-- Generated from rows.json. Do not edit; run
     python3 -I verification/tools/check_characterization.py --write -->

**This is an inventory of evidence and gaps, not a finished characterization,
and it is not T1 item 8 evidence.** #353 owns the figures and the item 8
attestation. Nothing here is measured silicon data. A `cited` entry names the
record that bears on a row, within the stated scope; it is not a pass verdict.
The row text is in [`spec/soc.md`](../spec/soc.md) § Parameter table.
"""


def text(value):
    return isinstance(value, str) and bool(value.strip())


def record_errors(root, where, record):
    path = record.get("path") if isinstance(record, dict) else None
    if not text(path):
        return [f"{where}: record has no path"]
    parts = path.split("/")
    if parts[:2] != ["verification", "records"] or len(parts) != 4 or ".." in parts:
        return [f"{where}: {path!r} is not a verification/records/<kind>/<record> directory"]
    provenance = root / path / "provenance.json"
    if not provenance.is_file():
        return [f"{where}: cited path {path} does not exist or has no provenance.json"]
    try:
        commit = json.loads(provenance.read_text())["commit"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        return [f"{where}: cannot read the commit from {path}/provenance.json: {e}"]
    if record.get("commit") != commit:
        return [f"{where}: commit {record.get('commit')!r} differs from {commit!r} in {path}/provenance.json"]
    return []


def entry_errors(root, where, entry, figure=False):
    if not isinstance(entry, dict):
        return [f"{where}: not an object"]
    status, records = entry.get("status"), entry.get("records")
    issues = entry.get("issues", [])
    if not isinstance(issues, list) or not all(isinstance(n, int) for n in issues):
        return [f"{where}: issues must be a list of issue numbers"]
    if status == "not_measured":
        errs = [] if text(entry.get("reason")) else [f"{where}: not_measured without a reason"]
        if records or "value" in entry:
            errs.append(f"{where}: not_measured must not carry records or a value")
        return errs
    if status != "cited":
        return [f"{where}: status {status!r} is neither 'cited' nor 'not_measured'"]
    if not isinstance(records, list) or not records:
        return [f"{where}: cited without records"]
    errs = [e for r in records for e in record_errors(root, where, r)]
    if not text(entry.get("scope")):
        errs.append(f"{where}: cited without a scope")
    if figure:
        if not isinstance(entry.get("value"), (int, float)) or not text(entry.get("unit")):
            errs.append(f"{where}: a cited figure needs a numeric value and a unit")
        if entry.get("layout_state") not in ROUTED_STATES:
            errs.append(f"{where}: layout_state must be one of {sorted(ROUTED_STATES)}")
        for r in records:
            parts = str(r.get("path", "")).split("/") if isinstance(r, dict) else []
            if len(parts) > 2 and parts[2] in PRE_ROUTE_KINDS:
                errs.append(f"{where}: a {parts[2]} record is pre-route and cannot source a figure")
    return errs


def check(root, data):
    want = [r["id"] for r in json.loads((root / "spec" / "soc.rows.json").read_text())["rows"]]
    rows = data["rows"]
    got = [r.get("id") for r in rows]
    errs = [f"row {i}: missing from rows.json" for i in want if i not in got]
    errs += [f"row {i}: not in spec/soc.rows.json" for i in got if i not in want]
    errs += [f"row {i}: duplicated" for i in sorted({i for i in got if got.count(i) > 1}, key=str)]
    for r in rows:
        where = f"row {r.get('id')}"
        if not text(r.get("title")):
            errs.append(f"{where}: no title")
        errs += entry_errors(root, where, r)
    figures = data["figures"]
    if set(figures) != set(METRICS):
        errs.append(f"figures: need exactly {sorted(METRICS)}, got {sorted(figures)}")
    for metric, slots in figures.items():
        if set(slots) != set(CORNERS):
            errs.append(f"figures {metric}: need exactly the corners {CORNERS}, got {sorted(slots)}")
        for corner, slot in slots.items():
            errs += entry_errors(root, f"figures {metric} {corner}", slot, figure=True)
    return errs


def cells(entry):
    """The status, evidence and note columns of one entry."""
    if entry["status"] == "cited":
        evidence = "<br>".join(f"[`{r['path'].split('/', 2)[2]}`](../{r['path']}/) at `{r['commit'][:7]}`"
                               for r in entry["records"])
        note = entry["scope"]
    else:
        evidence, note = "—", entry["reason"]
    issues = ", ".join(f"[#{n}]({REPO_URL}{n})" for n in entry.get("issues", [])) or "—"
    return f"`{entry['status']}` | {evidence} | {note} | {issues}"


def render(data):
    out = [HEADER, "## Spec rows\n",
           "| Row | Parameter | Status | Record and run commit | Scope or reason | Open issue |",
           "|---|---|---|---|---|---|"]
    out += [f"| {r['id']} | {r['title']} | {cells(r)} |" for r in data["rows"]]
    out += ["\n## Fmax, area and power per corner\n",
            "| Figure | Corner | Value | Status | Record and run commit | Scope or reason | Open issue |",
            "|---|---|---|---|---|---|---|"]
    for metric, label in METRICS.items():
        for corner in CORNERS:
            slot = data["figures"][metric][corner]
            value = (f"{slot['value']} {slot['unit']} ({slot['layout_state']})"
                     if slot["status"] == "cited" else "—")
            out.append(f"| {label} | `{corner}` | {value} | {cells(slot)} |")
    return "\n".join(out) + "\n"


def main(argv):
    args = [a for a in argv[1:] if a != "--write"]
    root = Path(args[0]) if args else Path(__file__).resolve().parents[2]
    report = root / "characterization" / "report.md"
    try:
        data = json.loads((root / "characterization" / "rows.json").read_text())
        errs = check(root, data)
        if not errs:
            if "--write" in argv:
                report.write_text(render(data))
            elif report.read_text() != render(data):
                errs = ["report.md differs from rows.json; regenerate it with --write"]
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        errs = [f"error: {e!r}"]
    for e in errs:
        print(e, file=sys.stderr)
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
