#!/usr/bin/env python3
"""Group the curated-deck findings by rule, cell, region and areaid.ce position.

    python3 -I analyze.py MACRO.gds curated.json OUT.json

Region: "bitcell-array" for a finding attributed to a cell named
sky130_fd_bd_sram__openram_dp_cell*, "periphery" for any other.
areaid.ce: whether the finding's bounding box lies wholly inside the merged
81/2 (core marker) shapes of the flattened macro.
"""
import bisect
import collections
import json
import sys

import klayout.db as db

gds, report, out = sys.argv[1:]
ly = db.Layout()
ly.read(gds)
top = ly.top_cell()
ce = db.Region(top.begin_shapes_rec(ly.layer(81, 2)))
ce.merge()
polys = list(ce.each())
rects = all(p.is_box() for p in polys)
boxes = sorted((p.bbox().left, p.bbox().bottom, p.bbox().right, p.bbox().top) for p in polys)
lefts = [b[0] for b in boxes]
widest = max(r - l for l, _, r, _ in boxes)


def inside(box):
    l, b, r, t = box["left"], box["bottom"], box["right"], box["top"]
    if not rects:
        # Non-rectangular marker: test the box (grown by 0 area if needed) as a region.
        probe = db.Region(db.Box(l, b, max(r, l + 1), max(t, b + 1)))
        return (probe - ce).is_empty()
    i = bisect.bisect_right(lefts, l) - 1
    while i >= 0 and lefts[i] >= l - widest:
        x1, y1, x2, y2 = boxes[i]
        if x1 <= l and y1 <= b and r <= x2 and t <= y2:
            return True
        i -= 1
    return False


violations = json.load(open(report))["violations"]
counts = collections.Counter()
for v in violations:
    cell = v["source_cell"]
    region = "bitcell-array" if (cell or "").startswith("sky130_fd_bd_sram__openram_dp_cell") else "periphery"
    counts[(v["rule"], str(cell), region, inside(v["bbox"]))] += 1

rows = [
    {"rule": r, "cell": c, "region": g, "inside_areaid_ce": i, "count": n}
    for (r, c, g, i), n in sorted(counts.items())
]
json.dump(
    {
        "areaid_ce_merged_polygons": len(polys),
        "areaid_ce_all_rectangles": rects,
        "total": len(violations),
        "rows": rows,
    },
    open(out, "w"),
    indent=1,
)
print(len(polys), rects, len(violations))
t = collections.Counter()
for row in rows:
    t[(row["rule"], row["region"], row["inside_areaid_ce"])] += row["count"]
for k, n in sorted(t.items()):
    print(k, n)
