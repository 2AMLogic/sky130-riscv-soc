#!/usr/bin/env python3
"""Compare Yosys-written gate-level netlists module by module (issue #333).

    verification/tools/compare_netlists.py [--allow-differ MODULE] [--json FILE]
        BASELINE OTHER [OTHER ...]

Writes one table per OTHER file against BASELINE and exits 1 when any module
other than those named --allow-differ differs. Stdlib only.

A plain text diff of two klt-synthesized netlists overstates a change: Yosys
numbers instances and internal wires in emission order, so one module whose
instances come out in another order diffs by thousands of lines while its
circuit is the same (verification/records/soc-synth/20261126T082834Z-69d441b).
So each module is compared in three steps, each reported on its own:

  declaration  every line that is not an instance (the module header, the
               port and wire declarations, the assigns), as text
  multiset     the instances as a multiset of (cell type, pin -> net
               connections), the instance name left out: the circuit itself
  text         the instances in file order, names included

A module is `identical` when its text is the same line for line, `order-only`
when the declaration and the multiset match and only the order or the instance
names differ, and `differs` otherwise. `order-only` passes: the logic is
unchanged. A module that differs reports its declaration delta, its per-cell-type
count delta and how many instances are on one side only, so a difference can be
read, not just counted.

One normalisation, stated: the directory of klt's sv2v scratch file, which
klt 0.9 embeds in the names of function-argument wires
(`\\sv2v_cast_32$func$<dir>/soc_top_sv2v.v:5386$3717.inp`). It is run-scoped --
it names the run directory, not the design -- and klt 0.10 drops it
(klayout-tools #4872, #5594). The directory is removed; the file name and the
line stay.
"""
import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

INSTANCE = re.compile(r"^\s+(\S+)\s+(\\?\S+)\s*\($")
SV2V_DIR = re.compile(r"\$func\$.*?([^/:]+\.v):")
PARAMOD = re.compile(r"^module \\\$paramod(?:\$([0-9a-f]+))?\\([^\s\\(]+)((?:\\[^\s\\(]+)*)")


def normalise(line):
    return SV2V_DIR.sub(r"$func$\1:", line.rstrip())


def split_modules(text):
    """The netlist as (preamble lines, {module header line: [line, ...]}, header to endmodule).

    The preamble is whatever precedes the first module: Yosys's `/* Generated
    by ... */` line.
    """
    modules, preamble, header, body = {}, [], None, []
    for raw in text.splitlines():
        line = normalise(raw)
        if header is None:
            if line.startswith("module "):
                header, body = line, []
            elif line.strip():
                preamble.append(line)
        else:
            body.append(line)
            if line == "endmodule":
                modules[header] = body
                header = None
    if header is not None:
        sys.exit(f"unterminated module: {header!r}")
    return preamble, modules


def parse_module(lines):
    """(declaration lines, [(cell type, instance name, ((pin, net), ...))])."""
    decls, instances, i = [], [], 0
    while i < len(lines):
        line = lines[i]
        m = INSTANCE.match(line)
        if not m:
            decls.append(line)
            i += 1
            continue
        cell, name, pins = m.group(1), m.group(2), []
        i += 1
        while lines[i].strip() != ");":
            pins.append(lines[i].strip().rstrip(",").replace(" ", ""))
            i += 1
        instances.append((cell, name, tuple(pins)))
        i += 1
    return decls, instances


def display_name(header):
    """`cve2_top`, `cve2_csr[111119ef]`, `cve2_alu[RV32B]`, `soc_sram_i[AW,USE_PORT1]`."""
    name = header[len("module "):].rstrip()
    m = PARAMOD.match(header)
    if m:
        tag = m.group(1) or ",".join(p.lstrip("\\").split("=")[0] for p in m.group(3).split("\\") if p)
        return f"{m.group(2)}[{tag[:8]}]"
    return name[:name.index("(")].rstrip()


def circuit(instances):
    return Counter((cell, tuple(sorted(pins))) for cell, _, pins in instances)


def compare_module(base, other):
    base_decls, base_inst = parse_module(base)
    other_decls, other_inst = parse_module(other)
    base_set, other_set = circuit(base_inst), circuit(other_inst)
    if base_decls == other_decls and base_inst == other_inst:
        status = "identical"
    elif base_decls == other_decls and base_set == other_set:
        status = "order-only"
    else:
        status = "differs"
    report = {
        "status": status,
        "instances": [len(base_inst), len(other_inst)],
        "cells_by_type": [dict(sorted(Counter(c for c, _, _ in base_inst).items())),
                          dict(sorted(Counter(c for c, _, _ in other_inst).items()))],
    }
    if status == "differs":
        report["declaration_lines_only_in"] = [len(set(base_decls) - set(other_decls)),
                                               len(set(other_decls) - set(base_decls))]
        report["instances_only_in"] = [sum((base_set - other_set).values()),
                                       sum((other_set - base_set).values())]
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--allow-differ", action="append", default=[], metavar="MODULE",
                    help="a module that is expected to differ (name, without its [..] tag); reported, not failed")
    ap.add_argument("--json", type=Path, help="also write the full comparison to this file")
    ap.add_argument("baseline", type=Path)
    ap.add_argument("other", type=Path, nargs="+")
    args = ap.parse_args()

    def read(path):
        data = path.read_bytes()
        return data.decode(), hashlib.sha256(data).hexdigest()

    base_text, base_sha = read(args.baseline)
    base_preamble, base = split_modules(base_text)
    base_names = {h: display_name(h) for h in base}
    result = {"baseline": {"path": str(args.baseline), "sha256": base_sha, "modules": len(base),
                           "preamble": base_preamble},
              "allow_differ": args.allow_differ, "comparisons": []}
    failed = False
    print(f"baseline {args.baseline} sha256 {base_sha[:16]}… {len(base)} modules")
    for path in args.other:
        text, sha = read(path)
        preamble, other = split_modules(text)
        comp = {"path": str(path), "sha256": sha, "byte_identical": text == base_text,
                "preamble_identical": preamble == base_preamble, "preamble": preamble, "modules": {}}
        bad = []
        for side, headers in (("baseline", set(base) - set(other)), ("other", set(other) - set(base))):
            for header in sorted(headers):
                name = base_names.get(header) or display_name(header)
                comp["modules"][name] = {"status": "missing", "on": side}
                bad.append(name)
        for header in base.keys() & other.keys():
            name = base_names[header]
            rep = comp["modules"][name] = compare_module(base[header], other[header])
            if rep["status"] == "differs" and name.split("[")[0] not in args.allow_differ:
                bad.append(name)
        counts = Counter(r["status"] for r in comp["modules"].values())
        comp["status_counts"] = dict(sorted(counts.items()))
        comp["failed_modules"] = sorted(bad)
        failed |= bool(bad)
        result["comparisons"].append(comp)

        print(f"\n{path} sha256 {sha[:16]}…  byte-identical: {comp['byte_identical']}"
              f"  generator line identical: {comp['preamble_identical']}")
        for name, rep in sorted(comp["modules"].items()):
            print(f"  {name:<36} {rep['status']}" + (f"  (only in {rep['on']})" if rep["status"] == "missing" else ""), end="")
            if rep["status"] in ("differs", "order-only") or name.split("[")[0] in args.allow_differ:
                print(f"  instances {rep['instances'][0]} -> {rep['instances'][1]}", end="")
            if rep["status"] == "differs":
                a, b = rep["cells_by_type"]
                delta = {c: b.get(c, 0) - a.get(c, 0) for c in sorted(a.keys() | b.keys())
                         if a.get(c, 0) != b.get(c, 0)}
                print(f"\n      declaration lines only in baseline/other: {rep['declaration_lines_only_in']}"
                      f"\n      instances only in baseline/other: {rep['instances_only_in']}"
                      f"\n      cell-type delta (other - baseline): {delta}", end="")
            print()
        print(f"  {len(comp['modules'])} modules: "
              + ", ".join(f"{v} {k}" for k, v in sorted(counts.items())))
        if bad:
            print(f"  FAILED: {', '.join(sorted(bad))} differ outside --allow-differ")
        else:
            print("  ok: every module outside --allow-differ has the same declaration and circuit")
    if args.json:
        args.json.write_text(json.dumps(result, indent=2) + "\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
