#!/usr/bin/env python3
"""Floor gap fillers for the IMADA flush plate in Container_V5.

Box cavity (from Container_V5.step): x -36..189, y -94..36, floor z = 14.1.
The 215 x 120 plate sits pushed into the back-left corner (x -36..179,
y -84..36), leaving 10.0 mm gaps along the front wall (y -94..-84, the wall
with the cable slot at x 25..73, 11.5-19 mm above the floor) and the right
wall (x 179..189).

  long bar  : 225 x 9.7 x 6.0 along the front wall. A full-length tunnel on the
              plate side of its underside (5.85 wide x 3.6 high) collects the probe
              cable from whichever plate groove it leaves by; a through-notch
              next to the wall below the slot lets the cable climb out.
  short bar : 9.7 x 119.7 x 6.0 solid, along the right wall.
Print both top face down (tunnel then opens upward, no supports).
"""
from pathlib import Path
import cadquery as cq

OUT = [Path("design/chamber_and_fixtures"),
       Path.home() / "Library/Mobile Documents/com~apple~CloudDocs/NHOS_print_tmp"]
T = 6.0; GAP = 10.0; CL = 0.15; W = GAP - 2 * CL          # 9.7 (short bar)
TUN_W, TUN_H = 5.85, 3.6
SLOT_X0, SLOT_X1 = 25.0, 73.0                             # box coords
NOTCH_X0, NOTCH_X1 = 44.0, 54.0; NOTCH_W = 4.0            # through-notch at the wall side

# long bar in its own frame: x 0..225 (box x = -36 + x), y 0..w (y=0 at the wall, y=w at plate)
L = 225.0 - 2 * CL
nx0 = NOTCH_X0 + 36 - CL


def long_bar(w):
    b = cq.Workplane("XY").box(L, w, T, centered=False)
    b = b.cut(cq.Workplane("XY").box(L, TUN_W, TUN_H, centered=False).translate((0, w - TUN_W, 0)))
    return b.cut(cq.Workplane("XY").box(NOTCH_X1 - NOTCH_X0, (w - TUN_W) + 0.01, T, centered=False)
                 .translate((nx0, 0, 0)))


# as-built front gap is ~0.5 mm narrower than the CAD 10 mm: print two wall-side leg widths
LONGS = {f"IMADA_filler_long_cable_leg{leg:.2f}": long_bar(TUN_W + leg) for leg in (3.35, 3.15)}
# small mark on the top face at the notch end so it is not installed reversed
short_bar = cq.Workplane("XY").box(W, 120.0 - 2 * CL, T, centered=False)

for o in OUT:
    o.mkdir(exist_ok=True)
    for name, obj in [*LONGS.items(), ("IMADA_filler_short", short_bar)]:
        cq.exporters.export(obj, str(o / f"{name}.stl"), tolerance=0.02, angularTolerance=0.1)
        cq.exporters.export(obj, str(o / f"{name}.step"))
for name, obj in [*LONGS.items(), ("short", short_bar)]:
    bb = obj.val().BoundingBox(); print(f"{name}: {bb.xlen:.2f} x {bb.ylen:.2f} x {bb.zlen:.2f} mm, vol {obj.val().Volume()/1000:.1f} cm3")
print(f"notch at bar x {nx0:.1f}..{nx0 + NOTCH_X1 - NOTCH_X0:.1f} mm from the LEFT end (box x {NOTCH_X0}..{NOTCH_X1}; slot {SLOT_X0}..{SLOT_X1})")
