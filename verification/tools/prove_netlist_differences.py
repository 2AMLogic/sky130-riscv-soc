#!/usr/bin/env python3
"""Prove, with Yosys equiv, the modules compare_netlists.py could not match.

    verification/tools/prove_netlist_differences.py [--out DIR] COMPARE_JSON LIBERTY

COMPARE_JSON is compare_netlists.py's --json output. Every module a comparison
left `differs` outside --allow-differ is cut out of both netlists -- the
comparison's and its baseline's -- renamed equiv_gold and equiv_gate, and proved:

    read_liberty (not -lib)   the cells' functions from the standard-cell Liberty
    equiv_make                one $equiv cell per module output bit, the two
                              modules' inputs tied together
    flatten                   the cells down to their functions
    equiv_simple -seq 5       each output bit, by SAT, over 5 time frames
    equiv_induct -seq 5       each output bit by induction
    equiv_status -assert      fails on any unproven bit

So "differs" is settled either way: proven the same logic for every input
sequence, or unproven, and the second exits 1. A module the comparison reports
`missing` is refused (exit 2): there is nothing to prove against. The proof is
of the bytes that were compared: every netlist is re-hashed and must still match
the sha256 the comparison recorded, so a stale JSON (a netlist re-synthesized
since) is refused too.

The netlists' auto-named objects are hidden first (renamed to private): every
cell (`_123_`; equiv_make pairs cells by name as well as wires, and after a
re-mapping the same name is a different cell) and the auto-named wires (`_123_`,
`_sv2v_*`, `unused_*`), which two mappings number differently. Ports keep their
names, and so does a module's named state (rf_reg_q, counter_q, ...), which is
what the sequential proof of a module with registers rests on.

Cells without a `function` in the Liberty are not turned into logic: that is
every sequential sky130_fd_sc_hd cell (their Liberty output carries an `ff`
group, not a function) as well as the tie cells. A module that uses one is
therefore not proved -- its proof stops with Yosys' "No SAT model available
for cell" and the module is reported `error`, which fails the run -- so the
proof as it stands is of combinational modules; a re-mapped module with
registers is reported, never passed. Every proof's two module files, its Yosys
script and log are written to DIR (default: equiv/ beside COMPARE_JSON) and are
the record.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compare_netlists import display_name, split_modules  # noqa: E402

SCRIPT = """read_liberty -ignore_miss_func -ignore_miss_dir {liberty}
read_verilog gold.v
read_verilog gate.v
rename -hide c:* w:_* w:_sv2v_* w:unused_*
hierarchy -check
proc
equiv_make equiv_gold equiv_gate equiv
hierarchy -top equiv
flatten
opt_clean
equiv_simple -seq 5
equiv_induct -seq 5
equiv_status -assert
"""
FOUND = re.compile(r"Found (\d+) \$equiv cells in equiv:")
PROVEN = re.compile(r"Of those cells (\d+) are proven and (\d+) are unproven\.")


def module_text(netlist, header, new_name):
    """The module `header` renamed `new_name`, as Verilog text."""
    _, modules = split_modules(netlist.read_text())
    body = ["module " + new_name + " " + header[header.index("("):]] + modules[header][:-1]
    return "\n".join(line + "\n" for line in body) + "endmodule\n"


def prove(out, gold_netlist, gate_netlist, header_gold, header_gate, liberty, yosys):
    out.mkdir(parents=True, exist_ok=True)
    (out / "gold.v").write_text(module_text(gold_netlist, header_gold, "equiv_gold"))
    (out / "gate.v").write_text(module_text(gate_netlist, header_gate, "equiv_gate"))
    (out / "equiv.ys").write_text(SCRIPT.format(liberty=liberty))
    with open(out / "equiv.log", "w") as log:
        run = subprocess.run([yosys, "-q", "-l", "equiv.log", "-s", "equiv.ys"],
                             cwd=out, stdout=log, stderr=subprocess.STDOUT)
    text = (out / "equiv.log").read_text()
    found, proven = FOUND.search(text), PROVEN.search(text)
    if not (found and proven):
        return {"status": "error", "yosys_exit": run.returncode,
                "error": next((l for l in text.splitlines() if l.startswith("ERROR")), text[-400:])}
    cells, ok = int(found.group(1)), int(proven.group(1))
    return {"status": "proven" if ok == cells and run.returncode == 0 else "unproven",
            "yosys_exit": run.returncode, "equiv_cells": cells, "proven": ok, "unproven": cells - ok}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, help="directory for the proofs (default: equiv/ beside the JSON)")
    ap.add_argument("--yosys", default="yosys")
    ap.add_argument("compare_json", type=Path)
    ap.add_argument("liberty", type=Path)
    args = ap.parse_args()

    report = json.loads(args.compare_json.read_text())
    out_root = args.out or args.compare_json.parent / "equiv"

    def read(record):
        data = Path(record["path"]).read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        if digest != record["sha256"]:
            sys.exit(f"{record['path']}: sha256 {digest[:16]}… is not the compared netlist's "
                     f"{record['sha256'][:16]}…: re-run compare_netlists.py")
        return data.decode()

    base_text = read(report["baseline"])
    _, base_modules = split_modules(base_text)
    base_headers = {display_name(h): h for h in base_modules}
    result, failed, refused = {"liberty": str(args.liberty.resolve()), "proofs": []}, False, False
    if not any(c["failed_modules"] for c in report["comparisons"]):
        print("nothing to prove: no module differs outside --allow-differ")
    for ci, comp in enumerate(report["comparisons"]):
        _, modules = split_modules(read(comp))
        headers = {display_name(h): h for h in modules}
        for name in comp["failed_modules"]:
            status = comp["modules"][name]["status"]
            if status != "differs":
                print(f"{comp['path']}: {name} is {status}, not differs: nothing to prove against", file=sys.stderr)
                refused = True
                continue
            out = out_root / f"{ci}_{name.split('[')[0]}"
            res = prove(out, Path(report["baseline"]["path"]), Path(comp["path"]),
                        base_headers[name], headers[name], args.liberty.resolve(), args.yosys)
            res.update(module=name, netlist=comp["path"], dir=str(out))
            result["proofs"].append(res)
            failed |= res["status"] != "proven"
            if res["status"] == "proven":
                print(f"{comp['path']}: {name} differs in text, proven equivalent: "
                      f"{res['proven']} of {res['equiv_cells']} $equiv cells proven ({out}/equiv.log)")
            elif res["status"] == "unproven":
                print(f"{comp['path']}: {name}: UNPROVEN: {res['unproven']} of {res['equiv_cells']} "
                      f"$equiv cells unproven, yosys exit {res['yosys_exit']} ({out}/equiv.log)")
            else:
                print(f"{comp['path']}: {name}: yosys failed, exit {res['yosys_exit']}: {res['error']}")
    out_root.mkdir(parents=True, exist_ok=True)
    (out_root / "equiv.json").write_text(json.dumps(result, indent=2) + "\n")
    return 2 if refused else 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
