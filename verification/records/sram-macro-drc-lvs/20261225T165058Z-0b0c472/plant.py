#!/usr/bin/env python3
"""Negative control: copy the macro GDS and plant one met1 spacing error.

    python3 -I plant.py IN.gds OUT.gds

Adds two 1.00 x 1.00 um met1 (68/20) squares to the top cell, 0.10 um apart
(rule minimum 0.14 um), 10 um left of and level with the bottom of the macro.
"""
import sys

import klayout.db as db

ly = db.Layout()
ly.read(sys.argv[1])
top = ly.top_cell()
bb = top.dbbox()
x, y = bb.left - 10.0, bb.bottom
met1 = ly.layer(68, 20)
top.shapes(met1).insert(db.DBox(x, y, x + 1.0, y + 1.0))
top.shapes(met1).insert(db.DBox(x + 1.1, y, x + 2.1, y + 1.0))
ly.write(sys.argv[2])
print(f"macro bbox {bb}; planted gap x=[{x + 1.0:.3f},{x + 1.1:.3f}] y=[{y:.3f},{y + 1.0:.3f}] um")
