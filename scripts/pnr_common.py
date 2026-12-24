"""Helpers shared by the place-and-route analysis scripts.

The scripts are run as ``python3 -I scripts/pnr_<name>.py``.  Isolated mode
leaves the script's directory off ``sys.path``, so each script inserts
``Path(__file__).resolve().parent`` before importing this module.
"""
import collections
import re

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
