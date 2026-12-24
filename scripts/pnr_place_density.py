#!/usr/bin/env python3
"""Per-bin standard-cell fill of a placed DEF in named regions (issue #37).

    python3 -I scripts/pnr_place_density.py PLACE.def NETLIST.v LEF [LEF ...]
         [--strip X0 Y0 X1 Y1] [--corridor X0 Y0 X1 Y1] [--also NAME X0 Y0 X1 Y1]
         [--bin-um B] [--top MODULE] [--tap-master MASTER] [--out-dir DIR]

Reads the DEF a `klt place-and-route` run wrote at `target_stage: "place"`, the
synthesized netlist and the LEF files that give the site height and each cell's
size.  For every bin it reports the occupied standard-cell area, the available
placement area and their ratio, and for every region the instance counts by
module.  Nothing is placed or routed.

Bin: a B um square (default 6.9, the router's GCell; a route-stage log says
``GRT-0023 Grid origin: (0, 0)``) on a grid with origin (0, 0), clipped to the
region.  Region defaults: the strip between instruction SRAM banks 1 and 2
(x 20.7-703.8, y 934.04-1000.50 um, the bounds layout/pnr-congestion-analysis.md
section 7.5 names) and the central corridor between the two macro columns
(x 703.8-1255.8, y 10-1940 um, the core's y range).  Two derived regions are
summarised as well: the corridor over the strip's y range, and the whole die.
--also adds more.

Available placement area: for each DEF row, the row's x span minus the x span
of every ``BLOCKAGES ... PLACEMENT RECT`` that overlaps the row in y.  klt
writes those rectangles for ``macros[].keepout``.  A cell placed in a clipped
row would overlap the blockage, so the whole row is unusable over that x span.
OpenROAD has already cut the rows around the macros.  LEF obstructions, PDN
straps and the PDN halo enter neither area.

Occupied standard-cell area: the cell's rectangle (DEF placement point, LEF
``SIZE``), clipped to the bin, by kind: ``synthesized`` (an instance of the
netlist at that hierarchical path), ``inserted`` (not in the netlist: resizer
and timing repair, ``+ SOURCE TIMING|NET`` in the DEF) and ``tapcell``.  Macros
are excluded.  A cell that lies outside the available area (no legal row span
contains it) is left out of every area and listed on its own.  An instance is
counted in the bin and region holding its placement point; a cell straddling a
boundary contributes area without being counted, and the summary says how many
do.

Module: the netlist module instance the cell's parent path names, resolved
through the netlist hierarchy from --top (default soc_top).  A cell whose parent
path is not a netlist module instance is reported under ``unresolved``.

The report goes to stdout.  With --out-dir DIR the script also writes
place_density.json (every table of the report), strip_bins.csv and
corridor_bins.csv (one row per bin: col, row, areas in 0.01 um^2, counts),
strip_cells.csv and corridor_cells.csv (one row per synthesized or inserted
instance whose placement point is in the region: col, row, kind, and the
index of its module in modules.csv; tapcells are counted per bin only), and
modules.csv.
"""
import argparse
import collections
import hashlib
import json
import math
import re
import sys
from pathlib import Path

AV, A_SYN, A_INS, A_TAP, N_SYN, N_INS, N_TAP = range(7)
KINDS = ("synthesized", "inserted", "tapcell")
AREA_OF = {"synthesized": A_SYN, "inserted": A_INS, "tapcell": A_TAP}
COUNT_OF = {"synthesized": N_SYN, "inserted": N_INS, "tapcell": N_TAP}
BIN_FIELDS = ("available", "synthesized", "inserted", "tapcell",
              "n_synthesized", "n_inserted", "n_tapcell")
AREAS = ("available_um2", "synthesized_um2", "inserted_um2", "tapcell_um2")
REGIONS = collections.OrderedDict([
    ("u_fabric/g_isram_1rw1r.u_isram/g_bank", "instruction SRAM macro"),
    ("u_fabric/g_isram_1rw1r.u_isram", "instruction SRAM wrapper"),
    ("u_fabric/u_dsram", "data SRAM"),
    ("u_fabric/u_rom", "ROM"),
    ("u_core/u_cve2_core", "core"),
    ("u_fabric/u_xbar", "crossbar"),
    ("u_fabric/", "fabric other"),
])
STRIP = (20.7, 934.04, 703.8, 1000.50)
CORRIDOR = (703.8, 10.0, 1255.8, 1940.0)
BASIS = (("synthesized_inserted", "synth+ins"), ("with_tapcells", "+tap"))


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def um(value, units):
    return value / units


def um2(value):
    return value / 1e6


def pct(x):
    return "n/a" if x is None else f"{100 * x:.1f}%"


def counts(counter):
    return ", ".join(f"{k} {n}" for k, n in sorted(counter.items())) or "none"


def read_lef(paths, units):
    sites, sizes = {}, {}
    for path in paths:
        text = Path(path).read_text()
        for m in re.finditer(r"^SITE (\S+)\s*\n(.*?)^END \1\s*$", text, re.DOTALL | re.MULTILINE):
            s = re.search(r"^\s*SIZE ([\d.]+) BY ([\d.]+)", m.group(2), re.MULTILINE)
            if s:
                sites[m.group(1)] = tuple(round(float(g) * units) for g in s.groups())
        for m in re.finditer(r"^MACRO (\S+)\s*\n(.*?)^END \1\s*$", text, re.DOTALL | re.MULTILINE):
            s = re.search(r"^\s*SIZE ([\d.]+) BY ([\d.]+)", m.group(2), re.MULTILINE)
            if s:
                sizes[m.group(1)] = tuple(round(float(g) * units) for g in s.groups())
    return sites, sizes


ROW_RE = re.compile(r"^ROW (\S+) (\S+) (-?\d+) (-?\d+) (\S+) DO (\d+) BY (\d+) STEP (-?\d+) (-?\d+)")
COMP_RE = re.compile(r"^\s*-\s+(\S+)\s+(\S+)\s+(.*?)\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+(\S+)\s*;\s*$")
BLK_RE = re.compile(r"^\s*-\s+PLACEMENT\s+RECT\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)")
DIE_RE = re.compile(r"^DIEAREA\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)")


def read_def(path):
    """UNITS, DIEAREA, ROWS, BLOCKAGES and COMPONENTS of a DEF, in DEF units."""
    d = {"units": None, "die": None, "rows": [], "blockages": [], "other_blockages": 0,
         "components": []}
    section = None
    with open(path) as lines:
        for line in lines:
            if section is None:
                m = re.match(r"^UNITS\s+(?:DISTANCE|DATABASE)\s+MICRONS\s+(\d+)", line)
                if m:
                    d["units"] = int(m.group(1))
                    continue
                m = DIE_RE.match(line)
                if m:
                    d["die"] = tuple(int(g) for g in m.groups())
                    continue
                m = ROW_RE.match(line)
                if m:
                    d["rows"].append((m.group(2), int(m.group(3)), int(m.group(4)), m.group(5),
                                      int(m.group(6)), int(m.group(7)), int(m.group(8)), int(m.group(9))))
                    continue
                if line.startswith("BLOCKAGES "):
                    section = "BLOCKAGES"
                elif line.startswith("COMPONENTS "):
                    section = "COMPONENTS"
                elif line.startswith(("SPECIALNETS ", "NETS ")):
                    break
            elif section == "BLOCKAGES":
                if line.startswith("END BLOCKAGES"):
                    section = None
                    continue
                m = BLK_RE.match(line)
                if m:
                    d["blockages"].append(tuple(int(g) for g in m.groups()))
                elif line.lstrip().startswith("-"):
                    d["other_blockages"] += 1
            else:
                if line.startswith("END COMPONENTS"):
                    section = None
                    continue
                m = COMP_RE.match(line)
                if m is None:
                    sys.exit(f"{path}: unparsed COMPONENTS line: {line.strip()[:100]}")
                d["components"].append((m.group(1).replace("\\", ""), m.group(2), int(m.group(4)),
                                        int(m.group(5)), m.group(6), m.group(3)))
    if d["units"] is None or d["die"] is None or not d["rows"]:
        sys.exit(f"{path}: no UNITS, DIEAREA or ROWS")
    return d


def subtract(spans, bx0, bx1):
    out = []
    for a, b in spans:
        if a < bx0:
            out.append((a, min(b, bx0)))
        if b > bx1:
            out.append((max(a, bx1), b))
    return [s for s in out if s[0] < s[1]]


def legal_rows(rows, height_of, blockages):
    """(y, height, x spans) per row after removing every blockage x span."""
    out = []
    for site, x, y, _orient, nx, _ny, sx, _sy in rows:
        h = height_of[site]
        spans = [(x, x + nx * sx)]
        for bx0, by0, bx1, by1 in blockages:
            if by0 < y + h and y < by1:
                spans = subtract(spans, bx0, bx1)
        out.append((y, h, spans))
    return out


INST_RE = re.compile(r"^\s+(\S+)\s+(\\\S+|\S+)\s*\(\n", re.MULTILINE)


def read_netlist(path, top):
    """Return (path -> module type for every module instance, instance paths, leaf cell types).

    A path is the hierarchical instance name with ``/`` separators, as the DEF
    writes it once its backslash escapes are removed.  The top module is ``""``.
    """
    mods = {}
    text = Path(path).read_text()
    for m in re.finditer(r"^module\s+(\\\S+|\S+?)\s*\(.*?\);\n(.*?)^endmodule", text,
                        re.DOTALL | re.MULTILINE):
        mods[m.group(1).lstrip("\\")] = [(c.lstrip("\\"), n.lstrip("\\"))
                                         for c, n in INST_RE.findall(m.group(2))]
    if top not in mods:
        sys.exit(f"{path}: no module {top}")
    path_type, insts, leaf_type, stack = {"": top}, set(), {}, [""]
    while stack:
        path = stack.pop()
        for cell, name in mods[path_type[path]]:
            child = f"{path}/{name}" if path else name
            insts.add(child)
            if cell in mods:
                if child not in path_type:
                    path_type[child] = cell
                    stack.append(child)
            else:
                leaf_type[child] = cell
    return path_type, insts, leaf_type


def module_label(module_type):
    if module_type is None:
        return "unresolved"
    if module_type.startswith("$paramod"):
        return module_type.split("\\")[1]
    return module_type


def area_label(name):
    best, best_len = "top", 0
    for prefix, label in REGIONS.items():
        if name.startswith(prefix) and len(prefix) > best_len:
            best, best_len = label, len(prefix)
    return best


class Region:
    def __init__(self, name, short, bounds, binsize):
        self.name, self.short, self.b = name, short, binsize
        self.x0, self.y0, self.x1, self.y1 = bounds
        self.bins = {}
        self.area = collections.Counter()
        self.count = collections.Counter()
        self.straddling = collections.Counter()
        self.excluded = collections.Counter()
        self.excluded_area = collections.Counter()
        self.by_module = collections.defaultdict(collections.Counter)
        self.by_module_area = collections.defaultdict(collections.Counter)
        self.by_label = collections.defaultdict(collections.Counter)
        self.cells = []
        for i in range(self.x0 // binsize, (self.x1 - 1) // binsize + 1):
            for j in range(self.y0 // binsize, (self.y1 - 1) // binsize + 1):
                self.bins[(i, j)] = [0] * 7

    def add_available(self, rows):
        for y, h, spans in rows:
            y_top, y_bot = min(y + h, self.y1), max(y, self.y0)
            if y_top <= y_bot:
                continue
            for a, b in spans:
                a, b = max(a, self.x0), min(b, self.x1)
                if a >= b:
                    continue
                for j in range(y_bot // self.b, (y_top - 1) // self.b + 1):
                    oy = min(y_top, (j + 1) * self.b) - max(y_bot, j * self.b)
                    for i in range(a // self.b, (b - 1) // self.b + 1):
                        self.bins[(i, j)][AV] += (min(b, (i + 1) * self.b) - max(a, i * self.b)) * oy

    def add_cell(self, kind, module, label, w, h, x, y, available):
        inside = self.x0 <= x < self.x1 and self.y0 <= y < self.y1
        xa, ya = max(x, self.x0), max(y, self.y0)
        xb, yb = min(x + w, self.x1), min(y + h, self.y1)
        overlaps = xa < xb and ya < yb
        if not available:
            if overlaps:
                self.excluded_area[kind] += (xb - xa) * (yb - ya)
            if inside:
                self.excluded[kind] += 1
            return
        if overlaps:
            for i in range(xa // self.b, (xb - 1) // self.b + 1):
                ox = min(xb, (i + 1) * self.b) - max(xa, i * self.b)
                for j in range(ya // self.b, (yb - 1) // self.b + 1):
                    oy = min(yb, (j + 1) * self.b) - max(ya, j * self.b)
                    self.bins[(i, j)][AREA_OF[kind]] += ox * oy
            self.area[kind] += (xb - xa) * (yb - ya)
            self.by_module_area[module][kind] += (xb - xa) * (yb - ya)
            if not inside:
                self.straddling[kind] += 1
        if inside:
            self.bins[(x // self.b, y // self.b)][COUNT_OF[kind]] += 1
            self.count[kind] += 1
            self.cells.append((x // self.b, y // self.b, kind, module))
            self.by_module[module][kind] += 1
            self.by_label[label][kind] += 1

    def totals(self):
        avail = sum(v[AV] for v in self.bins.values())
        cells = self.area["synthesized"] + self.area["inserted"]
        tap = self.area["tapcell"]
        return {
            "bounds_um": [self.x0, self.y0, self.x1, self.y1],
            "bins_total": len(self.bins),
            "bins_with_available_area": sum(1 for v in self.bins.values() if v[AV] > 0),
            "available_um2": avail,
            "synthesized_um2": self.area["synthesized"],
            "inserted_um2": self.area["inserted"],
            "tapcell_um2": tap,
            "fill_synthesized": self.area["synthesized"] / avail if avail else None,
            "fill_synthesized_inserted": cells / avail if avail else None,
            "fill_with_tapcells": (cells + tap) / avail if avail else None,
            "instances": {k: self.count[k] for k in KINDS},
            "straddling": {k: self.straddling[k] for k in KINDS if self.straddling[k]},
            "outside_available_area": {k: self.excluded[k] for k in KINDS if self.excluded[k]},
            "outside_available_area_um2": {k: self.excluded_area[k] for k in KINDS if self.excluded_area[k]},
        }

    def fill_of(self, v, with_tap):
        return (v[A_SYN] + v[A_INS] + (v[A_TAP] if with_tap else 0)) / v[AV] if v[AV] else None

    def distribution(self, with_tap=False):
        filled = [(self.fill_of(v, with_tap), i, j) for (i, j), v in self.bins.items() if v[AV] > 0]
        ratios = sorted(f for f, _i, _j in filled)
        if not ratios:
            return None

        def at(q):
            return ratios[min(len(ratios) - 1, max(0, math.ceil(q * len(ratios)) - 1))]

        return {
            "bins": len(ratios), "min": ratios[0], "p10": at(0.10), "median": at(0.50),
            "mean": sum(ratios) / len(ratios), "p90": at(0.90), "p99": at(0.99), "max": ratios[-1],
            "bins_at_least_45pct": sum(r >= 0.45 for r in ratios),
            "bins_at_least_50pct": sum(r >= 0.50 for r in ratios),
            "worst_bins": [{"fill": f, "col": i, "row": j} for f, i, j in sorted(filled)[::-1][:10]],
        }

    def module_rows(self):
        rows = []
        for module, counts_ in sorted(self.by_module.items(), key=lambda kv: (-sum(kv[1].values()), kv[0])):
            rows.append({"module_instance": module[0] or "(top)", "module_type": module[1],
                         **{f"n_{k}": counts_[k] for k in KINDS},
                         **{f"um2_{k}": self.by_module_area[module][k] for k in KINDS}})
        return rows

    def label_rows(self):
        return [{"label": label, **{f"n_{k}": counts_[k] for k in KINDS}}
                for label, counts_ in sorted(self.by_label.items(), key=lambda kv: -sum(kv[1].values()))]

    def profile(self, axis, band=1):
        """Sum the bins that share one GCell index (axis 0: column, 1: row).

        With band > 1 the key is the index divided by band."""
        out = collections.OrderedDict()
        for (i, j), v in sorted(self.bins.items()):
            acc = out.setdefault((j if axis else i) // band, [0] * 7)
            for n in range(7):
                acc[n] += v[n]
        return out


def profile_table(say, region, title, axis, band, units):
    prof = region.profile(axis, band)
    lo = region.y0 if axis else region.x0
    say(title)
    say(f"  {'bin':>5} {'from um':>9} {'available':>11} {'synth um2':>10} {'inserted':>9} {'tap':>8} "
        f"{'s+ins':>7} {'+tap':>7}  n synth / inserted / tap")
    for key, v in prof.items():
        say(f"  {key:>5} {um(max(key * band * region.b, lo), units):>9.2f} {um2(v[AV]):>11,.0f} "
            f"{um2(v[A_SYN]):>10,.0f} {um2(v[A_INS]):>9,.0f} {um2(v[A_TAP]):>8,.0f} "
            f"{pct(region.fill_of(v, False)):>7} {pct(region.fill_of(v, True)):>7}  "
            f"{v[N_SYN]} / {v[N_INS]} / {v[N_TAP]}")
    return [{"bin": key, **dict(zip(BIN_FIELDS, v, strict=True))} for key, v in prof.items()]


def main(argv=None):
    ap = argparse.ArgumentParser(description="Per-bin standard-cell fill of a placed DEF.")
    ap.add_argument("def_file")
    ap.add_argument("netlist")
    ap.add_argument("lef", nargs="+")
    ap.add_argument("--strip", nargs=4, type=float, default=STRIP, metavar=("X0", "Y0", "X1", "Y1"))
    ap.add_argument("--corridor", nargs=4, type=float, default=CORRIDOR, metavar=("X0", "Y0", "X1", "Y1"))
    ap.add_argument("--also", nargs=5, action="append", default=[], metavar=("NAME", "X0", "Y0", "X1", "Y1"))
    ap.add_argument("--bin-um", type=float, default=6.9)
    ap.add_argument("--top", default="soc_top")
    ap.add_argument("--tap-master", default="sky130_fd_sc_hd__tapvpwrvgnd_1")
    ap.add_argument("--out-dir")
    args = ap.parse_args(argv)

    d = read_def(args.def_file)
    units = d["units"]
    sites, sizes = read_lef(args.lef, units)
    height_of = {site: h for site, (_w, h) in sites.items()}
    missing_sites = sorted({r[0] for r in d["rows"] if r[0] not in height_of})
    if missing_sites:
        sys.exit(f"no SITE size in the LEF files for row site(s) {missing_sites}")
    path_type, _insts, leaf_type = read_netlist(args.netlist, args.top)
    rows = legal_rows(d["rows"], height_of, d["blockages"])
    spans_at_y = collections.defaultdict(list)
    for y, _h, spans in rows:
        spans_at_y[y].extend(spans)
    row_area = sum(nx * sx * height_of[site] for site, _x, _y, _o, nx, _ny, sx, _sy in d["rows"])

    binsize = round(args.bin_um * units)
    die = d["die"]

    def to_dbu(bounds):
        return tuple(round(float(v) * units) for v in bounds)

    strip_b, corr_b = to_dbu(args.strip), to_dbu(args.corridor)
    regions = collections.OrderedDict([
        ("strip", Region("strip", "strip", strip_b, binsize)),
        ("corridor", Region("corridor", "corridor", corr_b, binsize)),
        ("corridor over the strip's y range", Region(
            "corridor over the strip's y range", "corr@strip-y", (corr_b[0], strip_b[1], corr_b[2], strip_b[3]),
            binsize)),
        ("whole die", Region("whole die", "die", die, binsize)),
    ])
    for name, *bounds in args.also:
        regions[name] = Region(name, name, to_dbu(bounds), binsize)
    for region in regions.values():
        region.add_available(rows)

    kinds = collections.Counter()
    sources = collections.Counter()
    cross = collections.Counter()
    macros = collections.Counter()
    unresolved = collections.Counter()
    outside = collections.Counter()
    netlist_macros = {p for p, cell in leaf_type.items() if cell not in sizes}
    netlist_cells = set(leaf_type) - netlist_macros
    for name, master, x, y, _orient, flags in d["components"]:
        if master not in sizes:
            kinds["macro"] += 1
            macros[master] += 1
            continue
        source = re.search(r"\+ SOURCE (\w+)", flags)
        source = source.group(1) if source else "none"
        sources[source] += 1
        if master == args.tap_master:
            kind = "tapcell"
        elif name in netlist_cells:
            kind = "synthesized"
        else:
            kind = "inserted"
        cross[(kind, source)] += 1
        kinds[kind] += 1
        parent = name.rsplit("/", 1)[0] if "/" in name else ""
        module_type = path_type.get(parent)
        if module_type is None:
            unresolved[kind] += 1
        module = (parent, module_label(module_type))
        w, h = sizes[master]
        available = any(a <= x and x + w <= b for a, b in spans_at_y.get(y, []))
        if not available:
            outside[kind] += 1
        for region in regions.values():
            region.add_cell(kind, module, area_label(name), w, h, x, y, available)
    in_def = {c[0] for c in d["components"]}
    removed = sum(1 for p in netlist_cells if p not in in_def)

    out = []
    say = out.append
    say(f"{args.top} place-stage standard-cell fill, per bin (issue #37)")
    say("inputs")
    say(f"  def       {args.def_file}  sha256 {sha256(args.def_file)}")
    say(f"  netlist   {args.netlist}  sha256 {sha256(args.netlist)}")
    for lef in args.lef:
        say(f"  lef       {lef}  sha256 {sha256(lef)}")
    site0 = d["rows"][0][0]
    say(f"  def units {units} dbu/um; die {um(die[2], units)} x {um(die[3], units)} um")
    say(f"  rows      {len(d['rows'])} on site {site0} "
        f"({um(sites[site0][0], units)} x {um(height_of[site0], units)} um); "
        f"{len(spans_at_y)} y positions from {um(min(spans_at_y), units)} to "
        f"{um(max(spans_at_y) + height_of[site0], units)} um; "
        f"row area {um2(row_area):,.0f} um2 before the blockages")
    say(f"  placement blockages  {len(d['blockages'])} PLACEMENT RECT"
        + (f"; {d['other_blockages']} other blockage entries not counted" if d["other_blockages"] else ""))
    for bx0, by0, bx1, by1 in d["blockages"]:
        say(f"    ({um(bx0, units)}, {um(by0, units)}) - ({um(bx1, units)}, {um(by1, units)}) um")
    say(f"  bin       {args.bin_um} x {args.bin_um} um, grid origin (0, 0), clipped to the region")
    say("regions")
    for region in regions.values():
        say(f"  {region.name}: x {um(region.x0, units)}-{um(region.x1, units)}, "
            f"y {um(region.y0, units)}-{um(region.y1, units)} um; "
            f"{len(region.bins)} bins, "
            f"{sum(1 for v in region.bins.values() if v[AV] > 0)} with available area")
    say("instances")
    say(f"  components in the DEF  {len(d['components'])}: "
        + ", ".join(f"{k} {kinds[k]}" for k in (*KINDS, "macro")))
    say("  masters without a LEF size, counted as macros: "
        + ", ".join(f"{m} {n}" for m, n in macros.items()))
    say("  DEF source flags      " + ", ".join(f"{s} {n}" for s, n in sorted(sources.items())))
    say("  kind against source flag  " + ", ".join(f"{k}/{s} {n}" for (k, s), n in sorted(cross.items())))
    say(f"  netlist cell instances  {len(netlist_cells)} standard cells and {len(netlist_macros)} macros; "
        f"standard cells not in the DEF (removed by repair) {removed}")
    say("  module unresolved (parent path is not a netlist module instance): " + counts(unresolved))
    say("  cells outside the available placement area (left out of every area): " + counts(outside))
    say("summary (areas in um2; s = synthesized, s+i = synthesized + inserted, +tap adds tapcells)")
    say(f"  {'region':36} {'bins':>11} {'available':>12} {'synth':>10} {'inserted':>10} {'tap':>10} "
        f"{'fill s':>7} {'fill s+i':>8} {'fill+tap':>9}  n synth / inserted / tap")
    for region in regions.values():
        t = region.totals()
        say(f"  {region.name:36} {t['bins_with_available_area']:>6}/{t['bins_total']:<4} "
            f"{um2(t['available_um2']):>12,.0f} {um2(t['synthesized_um2']):>10,.0f} "
            f"{um2(t['inserted_um2']):>10,.0f} {um2(t['tapcell_um2']):>10,.0f} "
            f"{pct(t['fill_synthesized']):>7} {pct(t['fill_synthesized_inserted']):>8} "
            f"{pct(t['fill_with_tapcells']):>9}  {t['instances']['synthesized']} / "
            f"{t['instances']['inserted']} / {t['instances']['tapcell']}")
    say("per-bin fill (bins with available area)")
    say(f"  {'region':36} {'basis':>7} {'bins':>6} {'min':>6} {'p10':>6} {'median':>7} {'mean':>6} "
        f"{'p90':>6} {'p99':>6} {'max':>6} {'>=45%':>6} {'>=50%':>6}")
    dist = {}
    for name, region in regions.items():
        dist[name] = {}
        for basis, shown in BASIS:
            s = dist[name][basis] = region.distribution(basis == "with_tapcells")
            if s:
                say(f"  {name:36} {shown:>7} {s['bins']:>6} {pct(s['min']):>6} {pct(s['p10']):>6} "
                    f"{pct(s['median']):>7} {pct(s['mean']):>6} {pct(s['p90']):>6} {pct(s['p99']):>6} "
                    f"{pct(s['max']):>6} {s['bins_at_least_45pct']:>6} {s['bins_at_least_50pct']:>6}")
    for name in ("strip", "corridor"):
        s = dist[name]["synthesized_inserted"]
        say(f"  worst bins of the {name}: "
            + ", ".join(f"{pct(w['fill'])} at col {w['col']}, row {w['row']}" for w in s["worst_bins"][:5]))
    for name, region in regions.items():
        t = region.totals()
        if t["straddling"]:
            say(f"  {name}: cells straddling the boundary (area counted, instance not): " + counts(t["straddling"]))
        if t["outside_available_area"]:
            say(f"  {name}: cells outside the available area inside this region: "
                + ", ".join(f"{k} {t['outside_available_area'][k]} ({um2(t['outside_available_area_um2'][k]):,.0f} um2)"
                            for k in KINDS if k in t["outside_available_area"]))
    for name in ("strip", "corridor"):
        say(f"instances by module in the {name} (placement point inside)")
        say(f"  {'module instance':62} {'module type':28} {'synth':>6} {'inserted':>8} {'tap':>6} "
            f"{'synth um2':>10} {'inserted um2':>12}")
        for r in regions[name].module_rows():
            say(f"  {r['module_instance']:62} {r['module_type']:28} {r['n_synthesized']:>6} "
                f"{r['n_inserted']:>8} {r['n_tapcell']:>6} {um2(r['um2_synthesized']):>10,.1f} "
                f"{um2(r['um2_inserted']):>12,.1f}")
    say("instances by area label (the prefix table of scripts/pnr_gap_overflow.py; synthesized / inserted / tap)")
    labels = {name: region.label_rows() for name, region in regions.items()}
    names = list(collections.OrderedDict.fromkeys(r["label"] for rows_ in labels.values() for r in rows_))
    say(f"  {'label':26}" + "".join(f" {r.short[:14]:>18}" for r in regions.values()))
    for label in names:
        cells = []
        for name in regions:
            r = next((r for r in labels[name] if r["label"] == label), None)
            cells.append(f"{r['n_synthesized']}/{r['n_inserted']}/{r['n_tapcell']}" if r else "-")
        say(f"  {label:26}" + "".join(f" {c:>18}" for c in cells))

    profiles = {
        "strip_by_column": profile_table(say, regions["strip"], "strip by GCell column (all rows summed)", 0, 1, units),
        "strip_by_row": profile_table(say, regions["strip"], "strip by GCell row (all columns summed)", 1, 1, units),
        "corridor_by_column": profile_table(say, regions["corridor"], "corridor by GCell column (all rows summed)", 0, 1, units),
        "corridor_by_band": profile_table(say, regions["corridor"], "corridor by band of 10 GCell rows (all columns summed)", 1, 10, units),
    }
    print("\n".join(out))

    if args.out_dir:
        outdir = Path(args.out_dir)
        outdir.mkdir(parents=True, exist_ok=True)
        for name in ("strip", "corridor"):
            with open(outdir / f"{name}_bins.csv", "w") as fh:
                fh.write("col,row,available_um2,synthesized_um2,inserted_um2,tapcell_um2,"
                         "n_synthesized,n_inserted,n_tapcell\n")
                fh.writelines(f"{i},{j}," + ",".join(str(round(um2(a) * 100)) for a in v[:4])
                              + f",{v[N_SYN]},{v[N_INS]},{v[N_TAP]}\n"
                              for (i, j), v in sorted(regions[name].bins.items()))
        modules = sorted({cell[3] for region in regions.values() for cell in region.cells})
        with open(outdir / "modules.csv", "w") as fh:
            fh.write("module,module_instance,module_type\n")
            fh.writelines(f"{n},{m[0] or '(top)'},{m[1]}\n" for n, m in enumerate(modules))
        for name in ("strip", "corridor"):
            with open(outdir / f"{name}_cells.csv", "w") as fh:
                fh.write("col,row,kind,module\n")
                fh.writelines(f"{i},{j},{kind},{modules.index(m)}\n"
                              for i, j, kind, m in sorted(regions[name].cells) if kind != "tapcell")
        record = {
            "inputs": {"def": {"path": args.def_file, "sha256": sha256(args.def_file)},
                       "netlist": {"path": args.netlist, "sha256": sha256(args.netlist)},
                       "lef": [{"path": p, "sha256": sha256(p)} for p in args.lef]},
            "bin_um": args.bin_um, "def_units": units, "row_area_um2": um2(row_area),
            "instances": {"def_components": len(d["components"]),
                          **{k: kinds[k] for k in (*KINDS, "macro")},
                          "macros": dict(macros), "def_source_flags": dict(sources),
                          "kind_by_source_flag": {f"{k}/{s}": n for (k, s), n in cross.items()},
                          "netlist_cell_instances": len(netlist_cells), "netlist_macro_instances": len(netlist_macros),
                          "netlist_cells_not_in_def": removed,
                          "module_unresolved": dict(unresolved), "outside_available_area": dict(outside)},
            "regions": {}, "profiles": profiles,
        }
        for name, region in regions.items():
            t = region.totals()
            t["bounds_um"] = [um(v, units) for v in t["bounds_um"]]
            for k in AREAS:
                t[k] = um2(t[k])
            for k in ("outside_available_area_um2",):
                t[k] = {kind: um2(v) for kind, v in t[k].items()}
            t["distribution"] = dist[name]
            t["by_module"] = [{**r, **{f"um2_{k}": um2(r[f"um2_{k}"]) for k in KINDS}}
                              for r in region.module_rows()]
            t["by_label"] = region.label_rows()
            record["regions"][name] = t
        for prof in profiles.values():
            for row in prof:
                for k in ("available", "synthesized", "inserted", "tapcell"):
                    row[k] = um2(row[k])
        (outdir / "place_density.json").write_text(json.dumps(record, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
