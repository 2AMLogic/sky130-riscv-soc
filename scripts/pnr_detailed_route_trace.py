#!/usr/bin/env python3
"""Detailed-route trace of a ``klt place-and-route`` route-stage log (issue #37).

    python3 -I scripts/pnr_detailed_route_trace.py ROUTE_STAGE.log [--json OUT.json] [--csv OUT.csv]

Reads the OpenROAD stdout of the route stage and tabulates every
``detailed_route`` optimization iteration: the count ``DRT-0199`` reports, its
breakdown by violation type and layer (the ``Viol/Layer`` table, which must sum
to that count and may be omitted at zero) and the CPU and elapsed time of the
``DRT-0267`` line that follows it.  An iteration interrupted before ``DRT-0199``
is reported as ``in_progress`` with its last ``Completing N%`` line.  This script
reads saved logs.  OpenROAD reports per-iteration runtimes.  The service
record gives the wall-clock time when the run ended.
"""
import argparse
import csv
import json
import re
import sys

PASS = re.compile(r"^\[INFO DRT-0194\] Start detail routing\.")
START = re.compile(r"^\[INFO DRT-0195\] Start (\d+)(?:st|nd|rd|th) optimization iteration\.")
PROGRESS = re.compile(r"^\s+Completing (\d+)% with (\d+) violations\.")
COUNT = re.compile(r"^\[INFO DRT-0199\]\s+Number of violations = (\d+)\.")
HEADER = re.compile(r"^Viol/Layer\s+(\S.*)$")
ROW = re.compile(r"^(\S.*?)\s{2,}((?:\d+\s*)+)$")
TIME = re.compile(r"^\[INFO DRT-0267\] cpu time = (\d+):(\d+):(\d+), elapsed time = (\d+):(\d+):(\d+)")
WIRE = re.compile(r"^Total wire length = (\d+) um\.")
VIAS = re.compile(r"^Total number of vias = (\d+)\.")


def seconds(h, m, s):
    return int(h) * 3600 + int(m) * 60 + int(s)


def hms(total):
    total = int(total)
    return f"{total // 3600}:{total % 3600 // 60:02d}:{total % 60:02d}"


def parse_table(lines, i, path, violations):
    """Return the layers, counts by type, and index of the first unconsumed line."""
    header = HEADER.match(lines[i]) if i < len(lines) else None
    if header is None:
        if violations == 0:
            return [], {}, i
        sys.exit(f"{path}: line {i + 1}: expected a Viol/Layer header after DRT-0199")
    header_line = i + 1
    layers = header.group(1).split()
    types = {}
    i += 1
    while i < len(lines) and (row := ROW.match(lines[i])):
        name = row.group(1).strip()
        if name in types:
            sys.exit(f"{path}: line {i + 1}: duplicate violation type {name!r}")
        cells = [int(c) for c in row.group(2).split()]
        if len(cells) != len(layers):
            sys.exit(f"{path}: line {i + 1}: {len(cells)} counts for {len(layers)} layers")
        types[name] = dict(zip(layers, cells))
        i += 1
    if not types:
        sys.exit(f"{path}: line {i + 1}: no violation rows after the Viol/Layer header")
    total = sum(sum(row.values()) for row in types.values())
    if total != violations:
        sys.exit(f"{path}: line {header_line}: Viol/Layer table sums to {total}, DRT-0199 says {violations}")
    return layers, types, i


def parse(path):
    with open(path) as log:
        lines = log.read().splitlines()
    passes, iterations, cur = 0, [], None
    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if PASS.match(line):
            passes += 1
        elif (m := START.match(line)):
            cur = {"pass": passes, "iteration": int(m.group(1)), "state": "in_progress", "progress": []}
            iterations.append(cur)
        elif cur is not None and (m := PROGRESS.match(line)):
            cur["progress"].append([int(m.group(1)), int(m.group(2))])
        elif cur is not None and (m := COUNT.match(line)):
            cur.update(violations=int(m.group(1)), state="completed")
            cur["layers"], cur["types"], i = parse_table(lines, i, path, cur["violations"])
        elif cur is not None and cur["state"] == "completed":
            if (m := TIME.match(line)) and "elapsed_s" not in cur:
                cur["cpu_s"], cur["elapsed_s"] = seconds(*m.groups()[:3]), seconds(*m.groups()[3:])
            elif (m := WIRE.match(line)) and "wirelength_um" not in cur:
                cur["wirelength_um"] = int(m.group(1))
            elif (m := VIAS.match(line)) and "vias" not in cur:
                cur["vias"] = int(m.group(1))
    return passes, iterations


def compact(counts):
    return ";".join(f"{k}:{v}" for k, v in counts.items() if v)


def by_type(it):
    return {t: sum(row.values()) for t, row in it["types"].items()}


def by_layer(it):
    return {layer: sum(row[layer] for row in it["types"].values()) for layer in it["layers"]}


def csv_rows(iterations):
    previous = None
    for it in iterations:
        row = {"pass": it["pass"], "iteration": it["iteration"], "state": it["state"],
               "violations": it.get("violations", ""),
               "delta": it["violations"] - previous if it["state"] == "completed" and previous is not None else "",
               "last_progress_pct": it["progress"][-1][0] if it["progress"] else "",
               "progress_violations": it["progress"][-1][1] if it["progress"] else "",
               "cpu_s": it.get("cpu_s", ""), "elapsed_s": it.get("elapsed_s", ""),
               "wirelength_um": it.get("wirelength_um", ""), "vias": it.get("vias", ""),
               "by_type": compact(by_type(it)) if it["state"] == "completed" else "",
               "by_layer": compact(by_layer(it)) if it["state"] == "completed" else ""}
        if it["state"] == "completed":
            previous = it["violations"]
        yield row


def summary(passes, iterations):
    done = [it for it in iterations if it["state"] == "completed"]
    open_ = [it for it in iterations if it["state"] != "completed"]
    out = [f"detailed_route passes started (DRT-0194): {passes}",
           f"optimization iterations: {len(iterations)} started, {len(done)} completed, "
           f"{len(open_)} in progress at the end of the log"]
    for it in open_:
        last = f"Completing {it['progress'][-1][0]}% with {it['progress'][-1][1]} violations." if it["progress"] else "no progress line"
        out.append(f"  iteration {it['iteration']} of pass {it['pass']}: last line \"{last}\"")
    if not done:
        return out
    first, last = done[0], done[-1]
    counts = (f"violations after iteration {first['iteration']}: {first['violations']}; "
              f"after iteration {last['iteration']}: {last['violations']}")
    if first["violations"]:
        counts += f" ({(last['violations'] / first['violations'] - 1) * 100:+.1f} %)"
    out.append(counts)
    up = [(a, b) for a, b in zip(done, done[1:]) if b["violations"] > a["violations"]]
    out.append(f"iterations that ended with more violations than the one before: {len(up)}"
               + ("" if not up else " (" + ", ".join(f"{b['iteration']}: {a['violations']} -> {b['violations']}"
                                                     for a, b in up) + ")"))
    timed = [it for it in done if "elapsed_s" in it]
    if timed:
        lo, hi = min(timed, key=lambda it: it["elapsed_s"]), max(timed, key=lambda it: it["elapsed_s"])
        out.append(f"elapsed time per completed iteration: least {hms(lo['elapsed_s'])} (iteration {lo['iteration']}), "
                   f"most {hms(hi['elapsed_s'])} (iteration {hi['iteration']}); sum over the {len(timed)} timed "
                   f"iterations {hms(sum(it['elapsed_s'] for it in timed))}, cpu {hms(sum(it['cpu_s'] for it in timed))}")
        halves = (timed[:len(timed) // 2], timed[len(timed) // 2:])
        out.append("mean elapsed per iteration: " + "; ".join(
            f"{hms(sum(it['elapsed_s'] for it in h) / len(h))} over iterations {h[0]['iteration']}-{h[-1]['iteration']}"
            for h in halves if h))
    out.append(f"by type after iteration {last['iteration']}: {compact(by_type(last))}")
    out.append(f"by layer after iteration {last['iteration']}: {compact(by_layer(last))}")
    out.append(f"wire length after iteration {last['iteration']}: {last.get('wirelength_um', '?')} um; "
               f"vias {last.get('vias', '?')}")
    return out


def main(argv):
    parser = argparse.ArgumentParser(description="Summarize detailed-route iterations in an OpenROAD log.",
                                     allow_abbrev=False)
    parser.add_argument("log", metavar="ROUTE_STAGE.log")
    parser.add_argument("--json", metavar="OUT.json", help="write the full iteration trace")
    parser.add_argument("--csv", metavar="OUT.csv", help="write one row per iteration")
    args = parser.parse_args(argv[1:])
    passes, iterations = parse(args.log)
    for line in summary(passes, iterations):
        print(line)
    if args.json:
        with open(args.json, "w") as f:
            json.dump({"log": args.log, "passes_started": passes, "iterations": iterations}, f, indent=1)
            f.write("\n")
    if args.csv:
        rows = list(csv_rows(iterations))
        with open(args.csv, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["pass", "iteration", "state"])
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main(sys.argv)
