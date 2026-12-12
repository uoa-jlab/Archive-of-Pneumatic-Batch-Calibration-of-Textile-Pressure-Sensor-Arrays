#!/usr/bin/env python3
"""Flush-mount (guard-ring) floor plate for the IMADA button probe, plus plugs.

The probe is two concentric discs: a Ø19.94 x 3.4 mm base (not sensing, cable
exits from its side) and a floating Ø14.97 sensing top whose face is 6.0 mm
above the floor. The plate fills the cavity floor (same 215 x 120 footprint as
the Container_V5 infill blocks) and is exactly as thick as the probe, so the
bladder sees one flat floor and loads only the sensing disc through its
Ø15.3 window -- no protruding bump for the membrane to wrap around.

Each hole has a cable groove on the underside running to the -Y long edge;
orient that edge toward the box's tube/FPC slot. Unused holes take a plug
(printed with the same groove notch so a cable can pass underneath).

Outputs STEP + STL next to the Container_V5 files.
"""
from pathlib import Path
import cadquery as cq

OUT = Path("design/chamber_and_fixtures")

W, H = 215.0, 120.0            # plate footprint (= infill blocks, known to fit)
T = 6.0                        # = probe height: sensing face flush with plate top
BASE_D, BASE_H = 20.6, 3.6     # pocket for the Ø19.94 x 3.4 base (FDM holes print ~0.15 small)
WIN_D = 15.5                   # window for the Ø14.97 sensing disc (~0.2 radial gap as printed)
GROOVE_W, GROOVE_H = 4.4, 3.4  # cable + glue cone (~2 mm) channel on the underside
XS = [-80.0, -40.0, 0.0, 40.0, 80.0]   # 5 x 3 grid (x along the 215 mm length)
YS = [-35.0, 0.0, 35.0]
CLEAR = 0.15                   # plug clearance per side


def plate():
    p = cq.Workplane("XY").box(W, H, T, centered=(True, True, False))
    for x in XS:
        for y in YS:
            p = p.cut(cq.Workplane("XY").center(x, y).circle(BASE_D / 2).extrude(BASE_H))
            p = p.cut(cq.Workplane("XY").center(x, y).circle(WIN_D / 2).extrude(T))
            # groove from the hole centre to the -Y edge
            L = y + H / 2
            p = p.cut(cq.Workplane("XY").center(x, (y - H / 2) / 2)
                      .rect(GROOVE_W, L).extrude(GROOVE_H))
    # small orientation mark on the top face at the groove (-Y) side, +X corner
    p = p.cut(cq.Workplane("XY").workplane(offset=T - 0.4)
              .center(W / 2 - 8, -H / 2 + 6).rect(8, 3).extrude(0.4))
    return p


def plug():
    b = cq.Workplane("XY").circle(BASE_D / 2 - CLEAR).extrude(BASE_H)
    t = cq.Workplane("XY").workplane(offset=BASE_H).circle(WIN_D / 2 - CLEAR).extrude(T - BASE_H)
    pl = b.union(t)
    return pl.cut(cq.Workplane("XY").rect(GROOVE_W + 2 * CLEAR, BASE_D + 2).extrude(GROOVE_H))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name, obj in [("IMADA_flush_plate_5x3_T6.0", plate()), ("IMADA_flush_plug", plug())]:
        cq.exporters.export(obj, str(OUT / f"{name}.step"))
        cq.exporters.export(obj, str(OUT / f"{name}.stl"), tolerance=0.02, angularTolerance=0.1)
        bb = obj.val().BoundingBox()
        print(f"{name}: {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.2f} mm, vol {obj.val().Volume()/1000:.1f} cm3")
    print("hole centres (plate coords, mm from centre):", [(x, y) for y in YS for x in XS])
