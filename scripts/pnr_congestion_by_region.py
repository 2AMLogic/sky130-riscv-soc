#!/usr/bin/env python3
"""Bin an OpenROAD global-route congestion report by macro footprint (issue #37).

    python3 -I scripts/pnr_congestion_by_region.py REQUEST.json MACRO.lef CONG.rpt [MAX_REGIONS]

CONG.rpt is the file written by `global_route -congestion_report_file`.  Each
violation is assigned to the macro footprint its g-cell centre lies in
("inside"), to the free space between/around the macros of a column
("channel/edge"), or to the space outside the columns ("open").  The sum of the
reported congestion and the number of violations whose capacity is 0 are given
per bin.  The router's own per-layer table does not carry this breakdown.

With MAX_REGIONS, the table is replaced by a JSON list of the worst MAX_REGIONS
overflowed g-cells, worst first, in the shape of the `overflow_regions` entry
of a `klt place-and-route` response (klt 0.9.2): direction, layer (null: this
OpenROAD prints `-`), bbox_um, capacity, usage, overflow, and macro / where
(`inside_footprint` when the g-cell centre lies in the footprint,
`keepout_band` when it lies in the footprint plus the halo/keepout margin,
else null).  A route stage that fails GRT-0116 returns an error document with
no such list, so this derives it from the report the same stage wrote.
"""
import collections
import json
import re
import sys


def margins(m):
    """Per-side halo/keepout margin of one request macro entry (0 when unset)."""
    out = {"left": 0.0, "bottom": 0.0, "right": 0.0, "top": 0.0}
    for key in ("halo", "keepout"):
        v = m.get(key)
        if v is None:
            continue
        sides = {s: v for s in out} if isinstance(v, (int, float)) else v
        out = {s: max(base, float(sides.get(s, 0))) for s, base in out.items()}
    return out


def main(req, lef, rpt, max_regions=None):
    w, h = map(float, re.search(r"SIZE ([\d.]+) BY ([\d.]+)", open(lef).read()).groups())
    macros = json.load(open(req))["macros"]
    for m in macros:
        m["_margin"] = margins(m)
    xs = sorted({m["x_um"] for m in macros})

    def where(x, y):
        for m in macros:
            mg = m["_margin"]
            if m["x_um"] <= x <= m["x_um"] + w and m["y_um"] <= y <= m["y_um"] + h:
                return "inside macro", m, "inside_footprint"
        for m in macros:
            mg = m["_margin"]
            if (m["x_um"] - mg["left"] <= x <= m["x_um"] + w + mg["right"]
                    and m["y_um"] - mg["bottom"] <= y <= m["y_um"] + h + mg["top"]):
                return "column channel/edge", m, "keepout_band"
        if any(x0 - 20 <= x <= x0 + w + 20 for x0 in xs):
            return "column channel/edge", None, None
        return "open (std-cell region / die edge)", None, None

    n, tot, cap0 = collections.Counter(), collections.Counter(), collections.Counter()
    regions = []
    pat = (r"violation type: (\w+) congestion.*?capacity:(\d+) usage:(\d+) congestion:(\d+)"
           r"\s+bbox = \(([\d.]+), ([\d.]+)\) - \(([\d.]+), ([\d.]+)\)")
    for m in re.finditer(pat, open(rpt).read(), re.S):
        d, cap, use, cong, x1, y1, x2, y2 = m.groups()
        x1, y1, x2, y2 = map(float, (x1, y1, x2, y2))
        region, macro, kind = where((x1 + x2) / 2, (y1 + y2) / 2)
        k = (d, region)
        n[k] += 1
        tot[k] += int(cong)
        cap0[k] += cap == "0"
        regions.append({
            "direction": d.lower(),
            "layer": None,
            "bbox_um": [x1, y1, x2, y2],
            "capacity": int(cap),
            "usage": int(use),
            "overflow": int(cong),
            "macro": macro["instance"].replace("\\\\", "\\").replace("\\", "") if macro else None,
            "where": kind,
        })
    if max_regions is not None:
        regions.sort(key=lambda r: (-r["overflow"], r["bbox_um"][1], r["bbox_um"][0]))
        print(json.dumps(regions[:max_regions], indent=1))
        return
    print(f"{'direction':11} {'region':36} {'tiles':>6} {'sum overflow':>13} {'tiles cap=0':>12}")
    for k in sorted(n):
        print(f"{k[0]:11} {k[1]:36} {n[k]:6d} {tot[k]:13d} {cap0[k]:12d}")
    print(f"total overflow {sum(tot.values())} in {sum(n.values())} tiles")


if __name__ == "__main__":
    if len(sys.argv) not in (4, 5):
        sys.exit(__doc__)
    main(*sys.argv[1:4], max_regions=int(sys.argv[4]) if len(sys.argv) == 5 else None)
