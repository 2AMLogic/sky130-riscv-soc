#!/usr/bin/env bash
# Synthesize one scratch gate-level netlist per SoC firmware image (issue #333).
#
#   scripts/synth-soc-gate.sh [image ...]
#
# For each image (default: banner echo gpio timer) run `klt synthesize` on a
# copy of flow/soc/synth_request.json that differs from it only in the
# SOC_ROM_HEX define (firmware/soc/<image>.hex) and in where the run writes,
# and leave the result under build/soc_gate/<image>/ (git-ignored):
#
#   synth_request.json   the generated request (the committed one, re-pathed)
#   synth_result.json    klt's unedited JSON output
#   out/                 klt's run directory; the netlist is out/soc_top_synth.v
#
# netlist/soc_top_synth.v, attest/ and evidence/ are not touched: the committed
# netlist stays the banner one, and `make -C verification soc-gate` simulates
# the other three images on these scratch netlists. `make -C verification
# soc-gate-compare` checks each scratch netlist against the committed one per
# module (verification/tools/compare_netlists.py).
#
# The banner image is synthesized too: its scratch netlist is the control that
# the scratch flow itself changes nothing, so a difference in another image's
# netlist is the image's and not the flow's.
#
# fetch + hash-verify the pinned CVE2 sources and SRAM macro views, convert the
# core with sv2v, then run klt at the repo's one klt pin, PIN_KLT in
# scripts/setup-env.sh. KLT_SPEC overrides that pin; a run that overrides it
# must state the value used in its record's provenance.json. The Makefile
# targets set KLT_SPEC to the klt that synthesized the committed netlist
# (0.9.2), which PIN_KLT has moved away from: a scratch netlist from the pinned
# klt no longer reproduces the committed one, and soc-gate-compare's control
# would fail (record soc-synth/20261225T203000Z-924c1b6). Every image runs
# in sequence: one Yosys at a time. On a dispatch worker run with TMPDIR unset:
# klt synthesize deadlocks in Yosys' abc pass under the loom-sandbox TMPDIR,
# as every records/soc-synth provenance.json notes.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PDK="${PDK:-sky130A}"
PIN_KLT="$(sed -n 's/^PIN_KLT="\([0-9][0-9.]*\)".*/\1/p' scripts/setup-env.sh)"
test -n "$PIN_KLT" || { echo "no PIN_KLT in scripts/setup-env.sh" >&2; exit 1; }
KLT_SPEC="${KLT_SPEC:-klayout-tools==${PIN_KLT}}"
KLT=(uvx --from "$KLT_SPEC" klt)
# One watchdog budget per Yosys invocation (klt's own default is 300 s, which a
# loaded shared host can exceed on this design). The budget stops a run; it never
# changes the netlist a finished run writes. Set through the environment because
# the command-line flag is not in every klt release; a klt that does not read the
# variable keeps its own default.
export KLT_YOSYS_TIMEOUT_S="${YOSYS_TIMEOUT_S:-3600}"
BUILD="${SOC_GATE_BUILD:-$ROOT/build/soc_gate}"
IMAGES=("$@")
[[ ${#IMAGES[@]} -gt 0 ]] || IMAGES=(banner echo gpio timer)

echo "klt   ${KLT_SPEC}"
"$ROOT/scripts/fetch-cve2.sh"
"$ROOT/scripts/convert-cve2.sh"
"$ROOT/scripts/fetch-sram-macro.sh"

for image in "${IMAGES[@]}"; do
    test -r "firmware/soc/$image.hex" || { echo "no firmware/soc/$image.hex" >&2; exit 1; }
    dir="$BUILD/$image"
    rm -rf "$dir"
    mkdir -p "$dir"
    # The copy keeps every relative path of the committed request pointing at the
    # same file: each one is re-based on the new request's directory. SOC_ROM_HEX
    # stays relative to the repository root, which is the working directory klt
    # runs Yosys from and what the $readmemh in rtl/boot_rom.sv resolves against.
    python3 -I - flow/soc/synth_request.json "firmware/soc/$image.hex" "$dir/synth_request.json" <<'PY'
import json, os, sys

src, rom, dst = sys.argv[1:]
base = os.path.dirname(os.path.abspath(src))
req = json.load(open(src))
assert set(req) == {"schema", "engine", "sv_frontend", "sources", "hdl_toplevel", "run_id",
                    "defines", "macros", "latch_map", "pdk", "constraints"}, "synth_request.json grew: re-path the new field"
assert set(req["defines"]) == {"SOC_ROM_HEX", "SOC_SRAM_MACRO", "SYNTHESIS"}
assert req["defines"]["SOC_ROM_HEX"] == "firmware/soc/banner.hex"


def rebase(p):
    return os.path.relpath(os.path.join(base, p), os.path.dirname(os.path.abspath(dst))).replace(os.sep, "/")


req["sources"] = [rebase(p) for p in req["sources"]]
for macro in req["macros"]:
    for view in ("lef",):
        if macro.get(view):
            macro[view] = rebase(macro[view])
    macro["lib"] = {k: rebase(v) if v else v for k, v in macro["lib"].items()}
req["defines"]["SOC_ROM_HEX"] = rom
del req["run_id"]  # outputs.dir names the run directory; the two may not be combined
req["outputs"] = {"dir": "out"}
with open(dst, "w") as f:
    json.dump(req, f, indent=2)
    f.write("\n")
PY
    echo "synth $image -> $dir"
    "${KLT[@]}" synthesize "$dir/synth_request.json" --format json > "$dir/synth_result.json.tmp"
    # outputs.dir is the run directory, so the netlist is at a known place; klt's
    # report must agree, and the file must hash to the digest the report records.
    python3 -I - "$dir/synth_result.json.tmp" "$dir/out/soc_top_synth.v" <<'PY'
import hashlib, json, sys

report = json.load(open(sys.argv[1]))
if "error" in report:
    sys.exit("klt synthesize failed: " + report["error"]["message"])
net = open(sys.argv[2], "rb").read()
if not net:
    sys.exit("klt synthesize wrote an empty netlist: " + sys.argv[2])
digest = hashlib.sha256(net).hexdigest()
if report.get("netlist_sha256") not in (None, digest):
    sys.exit(f"netlist sha256 {digest} != the report's {report['netlist_sha256']}")
PY
    mv "$dir/synth_result.json.tmp" "$dir/synth_result.json"
    echo "ok    ${dir#"$ROOT"/}/out/soc_top_synth.v sha256 $(sha256sum "$dir/out/soc_top_synth.v" | cut -d' ' -f1)"
done
