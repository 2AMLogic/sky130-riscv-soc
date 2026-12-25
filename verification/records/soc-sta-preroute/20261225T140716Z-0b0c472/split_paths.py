"""Split the pre-route STA of soc_top by path group and list the worst logic paths.

Run from the repository root, after the two `klt sta` requests of this record
have run (their generated Tcl under `.klt/sta/` supplies the design load and
the constraints, so this script adds queries only):

    PDK_ROOT=$HOME/.ciel python3 verification/records/soc-sta-preroute/<this>/split_paths.py

Needs `openroad` on PATH. Writes `split_summary.json`, `ss_worst_logic_paths.json`
and `split_openroad.log` beside itself; the generated Tcl goes to build/split/.
"""

import json
import os
import re
import subprocess
from pathlib import Path

REC = Path(__file__).resolve().parent
ROOT = Path.cwd()
CORNERS = ("tt_025C_1v80", "ss_100C_1v60", "ff_n40C_1v95")
PERIODS = (20.0, 40.0)
LABEL = "macro paths use the `TT_1p8V_25C` view — not signoff"

BODY = r"""
set MACRO sky130_sram_2kbyte_1rw1r_32x512_8
set MULDIV {u_core/u_cve2_core/ex_block_i/genblk2.gen_multdiv_fast.multdiv_i/}
array set is_macro {}
set macro_inputs {}
set muldiv_pins {}
foreach c [get_cells -hierarchical *] {
    set name [get_full_name $c]
    if {[get_property $c ref_name] eq $MACRO} {
        set is_macro($name) 1
        foreach p [get_pins -of_objects $c] {
            if {[get_property $p direction] eq "input"} { lappend macro_inputs $p }
        }
    } elseif {[string first $MULDIV $name] == 0} {
        foreach p [get_pins -quiet -of_objects $c] {
            if {[get_property $p direction] eq "output"} { lappend muldiv_pins $p }
        }
    }
}
proc owner {pin} { set n [get_full_name $pin]; return [string range $n 0 [string last / $n]-1] }
proc split_by_macro {pins logicVar macroVar} {
    global is_macro
    upvar $logicVar l $macroVar m
    set l {}; set m {}
    foreach p $pins { if {[info exists is_macro([owner $p])]} { lappend m $p } else { lappend l $p } }
}
split_by_macro [all_registers -clock_pins -edge_triggered] launch macro_launch
set async_pins [all_registers -async_pins]
array set is_async {}
foreach p $async_pins { set is_async([get_full_name $p]) 1 }
# `all_registers -data_pins` also returns the asynchronous set/reset pins
split_by_macro [all_registers -data_pins -edge_triggered] data_pins unused
set capture {}
foreach p $data_pins { if {![info exists is_async([get_full_name $p])]} { lappend capture $p } }
set latch_d [all_registers -data_pins -level_sensitive]
set gate_pins [get_pins u_core/core_clock_gate_i/_3_/B]
set fabric_launch {}; set core_launch {}; set fabric_capture {}; set core_capture {}
foreach p $launch { if {[string match u_fabric/* [get_full_name $p]]} { lappend fabric_launch $p } else { lappend core_launch $p } }
foreach p $capture { if {[string match u_fabric/* [get_full_name $p]]} { lappend fabric_capture $p } else { lappend core_capture $p } }
puts "SIZE\tmacros\t[array size is_macro]"
puts "SIZE\tlogic_launch\t[llength $launch]"
puts "SIZE\tlogic_capture\t[llength $capture]"
puts "SIZE\tmacro_inputs\t[llength $macro_inputs]"
puts "SIZE\tasync_pins\t[llength $async_pins]"
puts "SIZE\tmuldiv_output_pins\t[llength $muldiv_pins]"

# worst path of one selection, plus its violating endpoints
proc group {name args} {
    foreach {side delay} {setup max hold min} {
        set ends [find_timing_paths -path_delay $delay -group_path_count 1 -endpoint_path_count 1 -sort_by_slack {*}$args]
        set worst ""
        foreach e $ends {
            if {$worst eq "" || [get_property $e slack] < [get_property $worst slack]} { set worst $e }
        }
        if {$worst eq ""} {
            puts "GROUP\t$name\t$side\tnone"
        } else {
            puts "GROUP\t$name\t$side\t[get_property $worst slack]\t[$worst check_role]\t[get_full_name [get_property $worst startpoint]]\t[get_full_name [get_property $worst endpoint]]"
        }
        foreach e [find_timing_paths -path_delay $delay -group_path_count 1000000 -endpoint_path_count 1 -slack_max 0 {*}$args] {
            if {[get_property $e slack] < 0} {
                puts "VIOL\t$name\t$side\t[get_full_name [get_property $e endpoint]]"
            }
        }
    }
}
group logic_reg_to_reg -from $launch -to $capture
group macro_launched -from $macro_launch
group macro_captured -to $macro_inputs
group latch_setup_hold -to $latch_d
group clock_gating -to $gate_pins
group reset_recovery_removal -to $async_pins
group logic_through_multdiv -from $launch -through $muldiv_pins -to $capture
group logic_core_to_core -from $core_launch -to $core_capture
group logic_fabric_to_fabric -from $fabric_launch -to $fabric_capture
group logic_core_to_fabric -from $core_launch -to $fabric_capture
group logic_fabric_to_core -from $fabric_launch -to $core_capture

if {$LIST_PATHS} {
    # report_checks starts a new search and invalidates path-end objects, so
    # read every field before the first report
    set rows {}
    foreach e [find_timing_paths -path_delay max -group_path_count 10 -endpoint_path_count 1 -sort_by_slack -from $launch -to $capture] {
        lappend rows [list [get_property $e slack] [get_property $e startpoint] [get_property $e endpoint]]
    }
    set i 0
    foreach row $rows {
        incr i
        lassign $row slack s d
        puts "PATH_BEGIN\t$i\t$slack\t[get_full_name $s]\t[get_full_name $d]"
        report_checks -path_delay max -from $s -to $d -fields {fanout capacitance slew input_pins} -digits 4
        puts "PATH_END\t$i"
    }
}
# the latch check, printed in full because it can borrow time
puts "LATCH_BEGIN"
report_checks -path_delay max -to $latch_d -digits 4
puts "LATCH_END"
"""

# one driver-pin row of report_checks: fanout cap slew delay time edge pin (cell)
ROW = re.compile(
    r"^\s*(\d+)\s+([\d.]+)\s+([\d.]+)\s+(-?[\d.]+)\s+([\d.]+)\s+[v^]\s+(\S.*?) \((sky130_\S+)\)$"
)


def preamble(corner: str, period: float) -> str:
    tcl = REC / ".klt" / "sta" / f"sta_soc_top_synth__{corner}.tcl"
    lines = tcl.read_text().splitlines()
    end = next(i for i, x in enumerate(lines) if x.startswith("set_wire_load_model"))
    text = "\n".join(lines[: end + 1])
    return re.sub(r"-period \S+", f"-period {period}", text)


def parse_path(head: list[str], body: list[str]) -> dict:
    stages = []
    for line in body:
        m = ROW.match(line)
        if m:
            fanout, cap, slew, delay, time, pin, cell = m.groups()
            stages.append(
                {
                    "pin": pin,
                    "cell": cell.removeprefix("sky130_fd_sc_hd__"),
                    "fanout": int(fanout),
                    "cap_pf": float(cap),
                    "slew_ns": float(slew),
                    "delay_ns": float(delay),
                    "arrival_ns": float(time),
                }
            )
    start = head[3].rsplit("/", 1)[0]
    logic = [s for s in stages if not s["pin"].startswith(start + "/")]
    return {
        "rank": int(head[1]),
        "slack_ns": round(float(head[2]), 4),
        "startpoint": head[3],
        "endpoint": head[4],
        "arrival_ns": stages[-1]["arrival_ns"],
        "logic_depth_cells": len(logic),
        "max_fanout": max(s["fanout"] for s in stages),
        "through_multdiv": any("multdiv_i/" in s["pin"] for s in stages),
        "through_fabric": any(s["pin"].startswith("u_fabric/") for s in stages),
        "stages": stages,
    }


def main() -> None:
    work = ROOT / "build" / "split"
    work.mkdir(parents=True, exist_ok=True)
    summary: dict = {
        "label_for_ss_ff_macro_paths": LABEL,
        "netlist": "netlist/soc_top_synth.v",
        "runs": [],
    }
    paths: list = []
    log: list[str] = []
    for period in PERIODS:
        for corner in CORNERS:
            list_paths = int(corner.startswith("ss") and period == 20.0)
            tcl = work / f"split_{corner}_{int(period)}ns.tcl"
            tcl.write_text(f"{preamble(corner, period)}\nset LIST_PATHS {list_paths}\n{BODY}")
            out = subprocess.run(
                ["openroad", "-no_init", "-exit", os.path.relpath(tcl, ROOT)],
                check=True,
                capture_output=True,
                text=True,
            ).stdout
            if "Error" in out:
                raise SystemExit(out)
            # the VIOL rows (one per violating endpoint) are counted below and left
            # out of the log; rule 2's label goes on each ss or ff macro row
            kept = [
                x + (f"\t{LABEL}" if x.startswith("GROUP\tmacro_") and not corner.startswith("tt") else "")
                for x in out.splitlines()
                if not x.startswith("VIOL\t")
            ]
            log.append("\n".join([f"===== {corner} {period} ns =====", *kept]) + "\n")
            run: dict = {"corner": corner, "period_ns": period, "sizes": {}, "groups": {}}
            violators: dict = {}
            head, body = None, []
            for line in out.splitlines():
                f = line.split("\t")
                if f[0] == "SIZE":
                    run["sizes"][f[1]] = int(f[2])
                elif f[0] == "GROUP":
                    rec = None
                    if f[3] != "none":
                        rec = {
                            "slack_ns": round(float(f[3]), 5),
                            "check": f[4],
                            "startpoint": f[5],
                            "endpoint": f[6],
                            "violating_endpoints": 0,
                        }
                    group = run["groups"].setdefault(f[1], {})
                    group[f[2]] = rec
                    macro = f[1].startswith("macro_")
                    if macro and not corner.startswith("tt"):
                        group["label"] = LABEL
                elif f[0] == "VIOL":
                    violators.setdefault((f[1], f[2]), set()).add(f[3])
                elif f[0] == "PATH_BEGIN":
                    head, body = f, []
                elif f[0] == "PATH_END":
                    paths.append(parse_path(head, body))
                    head = None
                elif head:
                    body.append(line)
            for (name, side), ends in violators.items():
                run["groups"][name][side]["violating_endpoints"] = len(ends)
            run["violating_endpoints_union"] = {
                side: len(set().union(*[e for (_, s), e in violators.items() if s == side]))
                for side in ("setup", "hold")
            }
            summary["runs"].append(run)
    (REC / "split_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")
    (REC / "ss_worst_logic_paths.json").write_text(
        json.dumps({"corner": "ss_100C_1v60", "period_ns": 20.0, "paths": paths}, indent=1) + "\n"
    )
    (REC / "split_openroad.log").write_text("\n".join(log).replace(str(ROOT) + "/", ""))


if __name__ == "__main__":
    main()
