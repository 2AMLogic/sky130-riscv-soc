#!/usr/bin/env python3
"""Positive-capacity overflow of one macro gap, from a saved report (issue #37).

    python3 -I scripts/pnr_gap_overflow.py REQUEST.json MACRO.lef CONG.rpt [NETLIST.v]
         [--gap-above=N]

Reads the ``global_route -congestion_report_file`` of a finished run, the request
it ran and the macro LEF, and tabulates every violated g-cell edge whose centre
lies between two stacked macros of one column (the gap), in the keep-out bands
above and below it, and on the macro boundary.  Edges with positive capacity are
listed separately from zero-capacity markers.  The nets named on the positive
edges are classified by kind (resizer/CTS/hold net names that do not exist in
the synthesized netlist, else synthesized) and by hierarchical scope; with
NETLIST.v the synthesized ones are further classified by the driver's and the
loads' instance region.  ``--gap-above=N`` picks the gap above the Nth macro
(from the bottom) of the leftmost column; the default is 1, the gap between
instruction SRAM banks 1 and 2.  Saved inputs only: nothing is placed or routed.

CONG.rpt rows carry no layer (this OpenROAD prints ``-``); the per-layer split
is in the run's ``global_route.log`` table, design-wide.
"""
import collections
import json
import math
import re
import sys

FLIP_Y = {"MX", "R180"}  # orientations that swap a macro's N and S sides
OUT_PINS = {"Y", "X", "Q", "Q_N", "HI", "LO"}
MACRO_OUT_PINS = {"dout0", "dout1"}
REGIONS = collections.OrderedDict([
    ("u_fabric/g_isram_1rw1r.u_isram/g_bank", "instruction SRAM macro"),
    ("u_fabric/g_isram_1rw1r.u_isram", "instruction SRAM wrapper"),
    ("u_fabric/u_dsram", "data SRAM"),
    ("u_fabric/u_rom", "ROM"),
    ("u_core/u_cve2_core", "core"),
    ("u_fabric/u_xbar", "crossbar"),
    ("u_fabric/", "fabric other"),
])


def lef_pins(path):
    text = open(path).read()
    w, h = map(float, re.search(r"SIZE ([\d.]+) BY ([\d.]+)", text).groups())
    pins = []
    for name, body in re.findall(r"PIN (\S+)\n(.*?)END \1\n", text, re.S):
        if name.startswith(("vccd", "vssd")):
            continue
        x1, y1, x2, y2 = map(float, re.search(
            r"RECT\s+([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+)", body).groups())
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        side = ("W" if cx < 3 else "E" if cx > w - 3 else "S" if cy < 3
                else "N" if cy > h - 3 else "int")
        pins.append((name, side, cx, cy))
    return w, h, pins


def parse_report(path):
    pat = (r"\s*(\w+) congestion\s+srcs: (.*?)\n"
           r"\s+comment: capacity:(\d+) usage:(\d+) "
           r"congestion:(\d+)\s+bbox = \(([\d.]+), ([\d.]+)\) - \(([\d.]+), ([\d.]+)\)")
    rows = []
    with open(path) as report:
        records = re.split(r"^[ \t]*violation type:", report.read(), flags=re.MULTILINE)
    # The first part is the preamble. Each declaration must supply its own bbox.
    for number, record in enumerate(records[1:], start=1):
        m = re.match(pat, record, re.DOTALL)
        if m is None:
            sys.exit(f"{path}: invalid violation record {number} (expected srcs, congestion details and bbox)")
        d, srcs, cap, use, cong, x1, y1, x2, y2 = m.groups()
        rows.append({
            "dir": "horizontal" if d.startswith("H") else "vertical",
            "nets": [s[4:] for s in srcs.split()],
            "capacity": int(cap), "usage": int(use), "overflow": int(cong),
            "x1": float(x1), "y1": float(y1), "x2": float(x2), "y2": float(y2),
        })
    return rows


def gcell_size(rows):
    steps = [round((r[b] - r[a]) * 1000) for r in rows for a, b in (("x1", "x2"), ("y1", "y2"))]
    steps += [round(r[k] * 1000) for r in rows for k in ("x1", "y1")]
    g = 0
    for s in steps:
        g = math.gcd(g, s)
    return g / 1000.0 if g else None


def place_pin(pin, macro, w, h):
    """LEF pin centre -> placed centre for a request macro entry."""
    name, x, y = pin[0], pin[2], pin[3]
    o = macro["orientation"]
    px = w - x if o in ("MY", "R180") else x
    py = h - y if o in FLIP_Y else y
    return name, macro["x_um"] + px, macro["y_um"] + py


def margins(m):
    out = {s: 0.0 for s in ("left", "bottom", "right", "top")}
    for key in ("keepout", "halo"):
        v = m.get(key)
        if v is None:
            continue
        sides = {s: v for s in out} if isinstance(v, (int, float)) else v
        out = {s: max(base, float(sides.get(s, 0))) for s, base in out.items()}
    return out


def expand_one(s, widths):
    """One connection term -> local net names.  Handles vectors (``a[7:0]``,
    ``a[3]``) and arrays of vectors (``bank_dout1[1] [30]``, Yosys writes a
    space between the two selects) using the module's declared widths."""
    s = s.strip()
    if s.startswith("\\"):
        parts = s[1:].split(None, 1)
        ident, sel = parts[0], (parts[1].strip() if len(parts) > 1 else "")
    else:
        m = re.match(r"^([\w\.\$]+)(.*)$", s)
        ident, sel = m.group(1), m.group(2).strip()
    if sel:
        m = re.match(r"^\[(\d+)(?::(\d+))?\]$", sel)
        if not m:
            return [ident + sel]
        if m.group(2) is None:
            return [f"{ident}[{m.group(1)}]"]
        hi, lo = int(m.group(1)), int(m.group(2))
    else:
        if ident not in widths:
            return [ident]
        hi, lo = widths[ident]
    step = -1 if hi >= lo else 1
    return [f"{ident}[{i}]" for i in range(hi, lo + step, step)]


def expand(conn, widths):
    conn = conn.strip()
    if conn.startswith("{"):
        out = []
        for p in conn.strip("{}").split(","):
            out += expand_one(p, widths)
        return out
    return expand_one(conn, widths)


def netlist_regions(netlist, regions):
    """Return flat net name -> (driver region, load region) using the prefix
    table ``regions`` (longest prefix wins)."""
    text = open(netlist).read()
    mods = {}
    for m in re.finditer(r"^module\s+(\\\S+|\S+?)\s*\(.*?\);\n(.*?)^endmodule",
                         text, re.S | re.M):
        mods[m.group(1).lstrip("\\")] = m.group(2)
    pin_re = re.compile(r"\.(\w+)\((.*?)\)\s*,?\n", re.S)
    inst_re = re.compile(r"^\s+(\S+)\s+(\\\S+|\S+)\s*\(\n(.*?)^\s*\);", re.S | re.M)
    assign_re = re.compile(r"^\s+assign\s+(.*?)\s*=\s*(.*?);\s*$", re.M)
    parsed = {}
    for name, body in mods.items():
        widths = {m.group(3).lstrip("\\"): (int(m.group(1)), int(m.group(2))) for m in re.finditer(
            r"^\s+(?:wire|input|output|inout)\s+\[(\d+):(\d+)\]\s+"
            r"(\\[^\s]+|[A-Za-z_]\w*)\s*;", body, re.M)}
        assignments = []
        for m in assign_re.finditer(body):
            lhs, rhs = expand(m.group(1), widths), expand(m.group(2), widths)
            if len(lhs) == len(rhs):
                assignments.extend(zip(lhs, rhs, strict=True))
        insts = []
        for m in inst_re.finditer(body):
            conns = [(pm.group(1), expand(pm.group(2), widths))
                     for pm in pin_re.finditer(m.group(3))]
            insts.append((m.group(1).lstrip("\\"), m.group(2).lstrip("\\"), conns))
        parsed[name] = {"widths": widths, "assignments": assignments, "insts": insts}

    def region_of(inst):
        best, best_len = "top", 0
        for prefix, label in regions.items():
            if inst.startswith(prefix) and len(prefix) > best_len:
                best, best_len = label, len(prefix)
        return best

    # Assignments and port connections join names for the same electrical net.
    # Scope each name to its instance so repeated instances stay independent.
    parents = {}

    def root(net):
        parents.setdefault(net, net)
        while net != parents[net]:
            parents[net] = parents[parents[net]]
            net = parents[net]
        return net

    def connect(left, right):
        parents[root(left)] = root(right)

    terminals = []

    def walk(modname, prefix):
        module = parsed[modname]
        for lhs, rhs in module["assignments"]:
            connect(prefix + lhs, prefix + rhs)
        for cell, iname, conns in module["insts"]:
            ipath = prefix + iname
            if cell in parsed:
                child_prefix = ipath + "/"
                for pin, nets in conns:
                    bits = expand_one(pin, parsed[cell]["widths"])
                    for bit, net in zip(bits, nets, strict=True):
                        connect(child_prefix + bit, prefix + net)
                walk(cell, child_prefix)
            else:
                region = region_of(ipath)
                for pin, nets in conns:
                    is_out = pin in OUT_PINS or (cell.startswith("sky130_sram")
                                                 and pin in MACRO_OUT_PINS)
                    terminals.extend((prefix + net, region, is_out) for net in nets)

    if "soc_top" in parsed:
        walk("soc_top", "")
    # A later connection can join two earlier nets. Collect the leaf regions
    # after the full walk, then make them available under every connected name.
    regions_by_net = collections.defaultdict(lambda: (set(), set()))
    for net, region, is_out in terminals:
        drivers, loads = regions_by_net[root(net)]
        (drivers if is_out else loads).add(region)
    pairs = {net: ("+".join(sorted(drivers)) or "-", "+".join(sorted(loads)) or "-")
             for net, (drivers, loads) in regions_by_net.items()}
    return {name: pairs[canonical] for name in parents if (canonical := root(name)) in pairs}


def base(net):
    return re.split(r"(?<!\\)/", net)[-1]


def kind(net):
    name = base(net)
    if name.startswith("clknet"):
        return "CTS"
    if name.startswith("delaynet"):
        return "hold repair"
    if re.match(r"^net\d+$", name):
        return "resizer"
    return "synthesized"


def scope(net):
    parts = re.split(r"(?<!\\)/", net)
    return "/".join(parts[:-1]) if len(parts) > 1 else "(top)"


def main(req_path, lef, rpt, netlist=None, gap_above=1):
    req = json.load(open(req_path))
    w, h, pins = lef_pins(lef)
    rows = parse_report(rpt)
    g = gcell_size(rows)
    if rows and g is None:
        sys.exit(f"{rpt}: cannot infer GCell pitch from the violation bounds")
    gcell = f"{g:g} um" if rows else "not inferred (no violations)"
    col_x = min(m["x_um"] for m in req["macros"])
    column = sorted((m for m in req["macros"] if m["x_um"] == col_x),
                    key=lambda m: m["y_um"])
    lo, hi = column[gap_above], column[gap_above + 1]
    lo_top = lo["y_um"] + h
    hi_bot = hi["y_um"]
    keep = max(margins(lo)["top"], margins(hi)["bottom"])
    xl, xr = col_x, col_x + w

    def band(r):
        cx, cy = (r["x1"] + r["x2"]) / 2, (r["y1"] + r["y2"]) / 2
        if not (xl - keep <= cx <= xr + keep):
            return None
        if cy <= lo_top or cy >= hi_bot:
            return None
        return "keep-out band" if (cy < lo_top + keep or cy > hi_bot - keep) else "gap"

    in_gap = [(band(r), r) for r in rows]
    in_gap = [(b, r) for b, r in in_gap if b]
    total = sum(r["overflow"] for _, r in in_gap)
    pos = [(b, r) for b, r in in_gap if r["capacity"] > 0]
    zero = [r for _, r in in_gap if r["capacity"] == 0]
    print(f"gcell {gcell}; gap above {lo['instance']} (y {lo_top:.2f} .. {hi_bot:.2f} um, "
          f"{hi_bot - lo_top:.2f} um), column x {xl:g} .. {xr:g} um, keep-out {keep:g} um, "
          f"placeable strip {hi_bot - lo_top - 2 * keep:.2f} um")
    print(f"violations with centre in the gap or its keep-out bands: {len(in_gap)} edges, "
          f"{total} overflow units")
    for direction in ("horizontal", "vertical"):
        for b in ("gap", "keep-out band"):
            sel = [r for bb, r in pos if bb == b and r["dir"] == direction]
            if sel:
                print(f"  {direction:10} {b:14} positive capacity: {len(sel):3d} edges, "
                      f"{sum(r['overflow'] for r in sel):3d} units, "
                      f"capacity {min(r['capacity'] for r in sel)}"
                      f"..{max(r['capacity'] for r in sel)}, "
                      f"usage {min(r['usage'] for r in sel)}..{max(r['usage'] for r in sel)}")
    pz = sum(r["overflow"] for _, r in pos)
    print(f"  positive-capacity edges: {len(pos)} edges, {pz} units; zero-capacity markers: "
          f"{len(zero)} edges, {sum(r['overflow'] for r in zero)} units")
    print("\nworst positive-capacity edges (overflow desc, then y, x):")
    print(f"{'dir':10} {'col':>4} {'row':>4} {'x1':>7} {'y1':>8} {'cap':>4} {'use':>4} "
          f"{'ovf':>4}  band")
    for b, r in sorted(pos, key=lambda t: (-t[1]["overflow"], t[1]["y1"], t[1]["x1"]))[:12]:
        print(f"{r['dir']:10} {round(r['x1'] / g):4d} {round(r['y1'] / g):4d} {r['x1']:7.1f} "
              f"{r['y1']:8.1f} {r['capacity']:4d} {r['usage']:4d} {r['overflow']:4d}  {b}")
    print("zero-capacity edges in the gap region:")
    for r in sorted(zero, key=lambda r: (r["dir"], r["y1"], r["x1"])):
        print(f"  {r['dir']:10} ({r['x1']:.1f}, {r['y1']:.1f})-({r['x2']:.1f}, {r['y2']:.1f}) "
              f"usage {r['usage']} overflow {r['overflow']} nets {len(r['nets'])}")

    facing = collections.Counter()
    xs = []
    for m, lef_side in ((lo, "S" if lo["orientation"] in FLIP_Y else "N"),
                        (hi, "N" if hi["orientation"] in FLIP_Y else "S")):
        for p in pins:
            if p[1] == lef_side:
                name, px, _ = place_pin(p, m, w, h)
                facing[re.sub(r"\[\d+\]", "[*]", name)] += 1
                xs.append(px)
    print(f"\npins facing the gap: {sum(facing.values())} ({dict(facing)}) "
          f"at x {min(xs):.1f} .. {max(xs):.1f} um")

    nets = collections.Counter()
    span = collections.defaultdict(set)
    for _, r in pos:
        for n in r["nets"]:
            nets[n] += 1
            if r["dir"] == "horizontal":
                span[n].add(round(r["x1"] / g))
    print(f"\ndistinct nets on the {len(pos)} positive-capacity edges: {len(nets)}; "
          f"(net, edge) incidences {sum(nets.values())}")
    kinds = collections.Counter(kind(n) for n in nets)
    inc = collections.Counter()
    for n, c in nets.items():
        inc[kind(n)] += c
    for k in ("synthesized", "resizer", "CTS", "hold repair"):
        if kinds[k]:
            print(f"  {k:12} {kinds[k]:4d} nets, {inc[k]:4d} incidences")
    print("  scopes of resizer / CTS / hold-repair nets:")
    sc = collections.Counter(scope(n) for n in nets if kind(n) != "synthesized")
    for s, c in sc.most_common():
        print(f"    {c:4d} {s}")
    print("  horizontal span over the listed edges, per net (first..last column -> nets):")
    sp = collections.Counter((min(c), max(c)) for c in span.values())
    for (a, b), c in sorted(sp.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        print(f"    {a:3d}..{b:3d} {c:4d}")
    fam = collections.Counter()
    for n in nets:
        if kind(n) == "synthesized":
            fam[(scope(n), re.sub(r"\[\d+\]$", "[*]", base(n)))] += 1
    print("  synthesized nets by scope and family (count >= 3):")
    for (s, f), c in fam.most_common():
        if c >= 3:
            print(f"    {c:4d} {s}/{f}")
    if netlist:
        table = netlist_regions(netlist, REGIONS)
        pairs = collections.Counter()
        unmatched = 0
        for n in nets:
            if kind(n) != "synthesized":
                continue
            t = table.get(n.replace("\\", ""))
            if t is None:
                unmatched += 1
                continue
            pairs[t] += 1
        print("  synthesized nets by driver region -> load region:")
        for (drv, loads), c in pairs.most_common():
            print(f"    {c:4d} {drv} -> {loads}")
        print(f"    ({unmatched} not found in the netlist)")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    gap = 1
    for a in sys.argv[1:]:
        if a.startswith("--gap-above="):
            gap = int(a.split("=", 1)[1])
    if len(args) not in (3, 4):
        sys.exit(__doc__)
    main(*args[:3], netlist=args[3] if len(args) == 4 else None, gap_above=gap)
