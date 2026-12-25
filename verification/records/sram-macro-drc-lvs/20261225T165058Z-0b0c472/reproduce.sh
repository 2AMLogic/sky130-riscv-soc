#!/usr/bin/env bash
# Run from the repository root, after scripts/fetch-sram-macro.sh.
# Outputs go to build/drc335/ (git-ignored). The recorded runs used these klt
# arguments but were launched separately, some in parallel.
# A non-zero klt exit is expected: 3 = findings/mismatch, 4 = coverage_unknown.
set -uo pipefail
REC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
W=build/drc335
M=sky130_sram_2kbyte_1rw1r_32x512_8
G=build/sram_macro/$M.gds
PDK_ROOT="${PDK_ROOT:-$HOME/.ciel}"
DRC=$PDK_ROOT/sky130A/libs.tech/klayout/drc/sky130A_mr.drc
K=(uvx --from klayout-tools==0.10.8 klt)
PY=(uvx --from klayout-tools==0.10.8 python -I)
mkdir -p "$W"

pdk_drc() { # layout sram_exclude name
    "${K[@]}" drc "$1" --engine klayout --deck-file "$DRC" \
        --deck-var feol=true --deck-var beol=true --deck-var offgrid=true \
        --deck-var "sram_exclude=$2" --deck-var thr=2 \
        --keep-deck-artifacts "$W/$3-art" --timeout-s 5000 \
        --format json -o "$W/$3.json" >"$W/$3.out" 2>&1
    echo "$3: exit $?"
}

# Curated deck. The report is about 1.4 GB.
"${K[@]}" drc "$G" --deck sky130 --format json -o "$W/curated.json" >/dev/null
echo "curated: exit $?"
"${PY[@]}" "$REC/analyze.py" "$G" "$W/curated.json" "$W/curated-summary.json"

pdk_drc "$G" false full-false
pdk_drc "$G" true full-true

# Negative controls.
"${PY[@]}" "$REC/plant.py" "$G" "$W/planted.gds"
pdk_drc "$W/planted.gds" false neg-pdk
"${K[@]}" drc "$W/planted.gds" --deck sky130 --rules met1.space.1 \
    --format json -o "$W/neg-curated.json" >/dev/null
echo "neg-curated: exit $?"

# LVS against the upstream netlist (request paths are relative to its own dir).
mkdir -p build/sram_netlists
cp "build/sram_macro/$M.lvs.sp" build/sram_netlists/m.lvs.sp
sed "s|\$PDK_ROOT|$PDK_ROOT|" "$REC/lvs-request.json" >"$W/lvs.json"
"${K[@]}" lvs "$W/lvs.json" --format json -o "$W/lvs-report.json" >/dev/null
echo "lvs: exit $?"
