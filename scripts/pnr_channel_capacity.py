#!/usr/bin/env python3
"""Channel-capacity analysis for the soc_top macro arrangement (issue #37).

Reads the macro placement in a klt place-and-route request and the macro LEF,
and for each vertical gap between stacked macros of one column reports the
signal pins facing the gap and the pins per micron of gap height.  A pin faces
a gap when its LEF side (after the placement orientation) points into it.
Power pins are excluded.  This is an estimate of demand placement, not a
router result; the router result is in each verification/records/soc-pnr/ run.

    python3 -I scripts/pnr_channel_capacity.py flow/soc/pnr_request.json build/sram_macro/<macro>.lef
"""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pnr_common import FLIP_Y, lef_pins


def main(req_path, lef):
    w, h, pins = lef_pins(lef)
    sides = collections.Counter(p[1] for p in pins)
    macros = json.load(open(req_path))["macros"]
    print(f"macro {w} x {h} um; signal pins by LEF side: {dict(sides)}")
    cols = collections.defaultdict(list)
    for m in macros:
        cols[round(m["x_um"])].append(m)
    for x, col in sorted(cols.items()):
        col.sort(key=lambda m: m["y_um"])
        print(f"column x={x}")
        for lo, hi in zip(col, col[1:]):
            gap = hi["y_um"] - (lo["y_um"] + h)
            top_of_lo = "S" if lo["orientation"] in FLIP_Y else "N"
            bot_of_hi = "N" if hi["orientation"] in FLIP_Y else "S"
            pins = sides[top_of_lo] + sides[bot_of_hi]
            print(f"  gap {gap:7.2f} um  facing {top_of_lo}+{bot_of_hi} = {pins:3d} pins  {pins / gap:5.2f} pins/um")


if __name__ == "__main__":
    main(*sys.argv[1:3])
