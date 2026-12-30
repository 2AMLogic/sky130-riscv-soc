"""Helpers shared by the place-and-route analysis scripts.

The scripts are run as ``python3 -I scripts/pnr_<name>.py``.  Isolated mode
leaves the script's directory off ``sys.path``, so each script inserts
``Path(__file__).resolve().parent`` before importing this module.
"""
import collections
import re
import sys

# Orientations that swap a macro's N and S sides (only N/S matter for vertical gaps).
FLIP_Y = {"MX", "R180"}

REGIONS = collections.OrderedDict([
    ("u_fabric/g_isram_1rw1r.u_isram/g_bank", "instruction SRAM macro"),
    ("u_fabric/g_isram_1rw1r.u_isram", "instruction SRAM wrapper"),
    ("u_fabric/u_dsram", "data SRAM"),
    ("u_fabric/u_rom", "ROM"),
    ("u_core/u_cve2_core", "core"),
    ("u_fabric/u_xbar", "crossbar"),
    ("u_fabric/", "fabric other"),
])


def yosys_module_bodies(path):
    """Yield (unescaped module name, body) pairs from a Yosys netlist."""
    with open(path) as netlist:
        text = netlist.read()
    for m in re.finditer(r"^module\s+(\\\S+|\S+?)\s*\(.*?\);\n(.*?)^endmodule",
                         text, re.S | re.M):
        yield m.group(1).lstrip("\\"), m.group(2)


def region_of(inst, regions):
    """Return the label of the longest matching instance prefix, or top."""
    best, best_len = "top", 0
    for prefix, label in regions.items():
        if inst.startswith(prefix) and len(prefix) > best_len:
            best, best_len = label, len(prefix)
    return best


def lef_pins(path):
    """Macro ``SIZE`` and the signal pins of a macro LEF, as ``(w, h, pins)``.

    ``pins`` lists ``(name, side, x, y)`` per signal pin: the centre of the
    pin's first ``RECT`` and the macro edge that centre lies on.  ``side`` is
    ``W``, ``E``, ``S`` or ``N`` when the centre is within 3 um of that edge,
    else ``int``.  Power pins (``vccd*``, ``vssd*``) are left out."""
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


def margins(m):
    """Per-side halo/keepout margin of one request macro entry (0 when unset)."""
    out = {s: 0.0 for s in ("left", "bottom", "right", "top")}
    for key in ("halo", "keepout"):
        v = m.get(key)
        if v is None:
            continue
        sides = {s: v for s in out} if isinstance(v, (int, float)) else v
        out = {s: max(base, float(sides.get(s, 0))) for s, base in out.items()}
    return out


def congestion_violations(path):
    """Violations of a ``global_route -congestion_report_file``, in file order.

    Each is a dict with ``direction`` (as spelled in the report), ``srcs``,
    ``capacity``, ``usage``, ``overflow`` and ``bbox`` (x1, y1, x2, y2).  Every
    declared violation must supply all of these itself; otherwise the script
    exits naming the file and the record, before the caller prints anything.
    A report without violations gives an empty list."""
    pat = (r"\s*(\w+) congestion\s+srcs: (.*?)\n"
           r"\s+comment: capacity:(\d+) usage:(\d+) "
           r"congestion:(\d+)\s+bbox = \(([\d.]+), ([\d.]+)\) - \(([\d.]+), ([\d.]+)\)")
    with open(path) as report:
        records = re.split(r"^[ \t]*violation type:", report.read(), flags=re.MULTILINE)
    rows = []
    # The first part is the preamble. Each declaration must supply its own bbox.
    for number, record in enumerate(records[1:], start=1):
        m = re.match(pat, record, re.DOTALL)
        if m is None:
            sys.exit(f"{path}: invalid violation record {number} (expected srcs, congestion details and bbox)")
        direction, srcs, cap, use, cong, *bbox = m.groups()
        rows.append({
            "direction": direction, "srcs": srcs.split(),
            "capacity": int(cap), "usage": int(use), "overflow": int(cong),
            "bbox": tuple(map(float, bbox)),
        })
    return rows
