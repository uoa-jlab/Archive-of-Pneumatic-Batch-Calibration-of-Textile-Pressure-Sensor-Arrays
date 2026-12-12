#!/usr/bin/env python3
"""Single-weight trays for the off-chamber F = P*S vs mg check (plan 08).

The knob-top weights (200 g Ø30.85, 500 g Ø37.8, 1000 g Ø48.3) cannot be
stacked, and side-by-side combinations would put the centre of mass off the
contact boss and tip it. So each tray carries ONE weight at a time, centred by
a stepped (terraced) pocket that fits all three bodies. Two contact diameters
give six pressure levels and vary S as well as m:

  d = 25 mm (491 mm^2): 200/500/1000 g -> ~4.6 / 10.5 / 20.5 kPa
  d = 20 mm (314 mm^2): 200/500/1000 g -> ~7.1 / 16.5 / 32.1 kPa

A centred single weight is very stable: on a 2 mm TPU pad the boss's rocking
stiffness is ~300x the weight's tipping moment. Both bosses stay inside one
pad's cell (neighbouring hole edges ~14.6 mm from the pad centre).
Print boss up, 100% infill, translucent PETG (sight the crosshair through it). Weigh each tray on the IMADA probe.
"""
from pathlib import Path
import cadquery as cq

OUT = [Path("design/chamber_and_fixtures"),
       Path.home() / "Library/Mobile Documents/com~apple~CloudDocs/NHOS_print_tmp"]
PLATE_D, PLATE_T, BOSS_H = 60.0, 6.0, 4.0
POCKETS = [(48.3, 1.2), (37.8, 2.4), (30.85, 3.6)]   # (weight body Ø, pocket depth from top)
CL = 0.4


def tray(boss_d):
    t = (cq.Workplane("XY").circle(boss_d / 2).extrude(BOSS_H)
         .faces(">Z").workplane().circle(PLATE_D / 2).extrude(PLATE_T))
    for d, depth in POCKETS:
        t = t.cut(cq.Workplane("XY").workplane(offset=BOSS_H + PLATE_T - depth)
                  .circle((d + CL) / 2).extrude(depth))
    # no chamfer: the flat contact face must be the full circle so S = pi*d^2/4 exactly
    # alignment crosshair on the pocket floor (top side only; the contact face stays flat):
    # print in translucent PETG and sight the cross through the tray onto the pad / probe disc
    floor = BOSS_H + PLATE_T - POCKETS[-1][1]
    for ang in (0, 90):
        t = t.cut(cq.Workplane("XY").workplane(offset=floor - 0.3).rect(POCKETS[-1][0], 0.6)
                  .extrude(0.3).rotate((0, 0, 0), (0, 0, 1), ang))
    return t


objs = {f"weight_tray_d{int(d)}_clear": tray(d) for d in (25.0, 20.0)}
objs.update({f"weight_soft_disc_d{int(d)}_t{int(t)}": cq.Workplane("XY").circle(d / 2).extrude(t)
             for d in (25.0, 20.0) for t in (2.0, 3.0)})
for o in OUT:
    o.mkdir(exist_ok=True)
    for old in o.glob("weight_tray_*"):
        old.unlink()
    for name, obj in objs.items():
        cq.exporters.export(obj, str(o / f"{name}.stl"), tolerance=0.02, angularTolerance=0.1)
        cq.exporters.export(obj, str(o / f"{name}.step"))
g = 9.80665
for name, obj in objs.items():
    if not name.startswith("weight_tray"):
        continue
    d = float(name.split("_d")[1].split("_")[0]); A = 3.14159265 * (d / 2) ** 2; mt = obj.val().Volume() / 1000 * 1.24
    lv = ", ".join(f"{m} g -> {(m + mt) / 1000 * g / (A * 1e-6) / 1000:.1f} kPa" for m in (200, 500, 1000))
    print(f"{name}: ~{mt:.0f} g PLA, contact {A:.0f} mm2 | {lv}")
