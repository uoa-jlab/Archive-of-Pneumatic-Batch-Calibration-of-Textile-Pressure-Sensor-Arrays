#!/usr/bin/env python3
"""Self-aligning dome puck for pushing a weight tray with the force stand (plan 08, stand test).

The stand's 16 mm flat head pressing flat-on-flat on the tray pocket forces the tray to the
head's angle, so on an uneven sensor the d25 boss loads one edge (RAMP2/RAMP3: response
~0.2 of pneumatic up to 16 kPa). This puck sits in the tray's innermost pocket (d30.85,
floor 6.4 mm above the boss face) and carries a spherical cap whose centre of curvature
lies on the boss contact face: the head touches the apex, the tray is free to tilt like a
dead weight, and the load line always passes through the centre of the contact face.

Geometry (mm): base disc d30.2 x 2, spherical cap h 3 (apex 5 above the pocket floor,
11.4 above the boss face -> R = 11.4, cap base d15.4). Print dome up, PLA 100 % infill,
0.1 mm layers near the top for a smooth apex. Written without CAD (solid of revolution).
"""
import struct
from pathlib import Path
import numpy as np

OUT = [Path("design/chamber_and_fixtures"),
       Path.home() / "Library/Mobile Documents/com~apple~CloudDocs/NHOS_print_tmp"]
BASE_D, BASE_T, CAP_H, FLOOR_ABOVE_FACE = 30.2, 2.0, 3.0, 6.4
R = BASE_T + CAP_H + FLOOR_ABOVE_FACE            # sphere centre at the boss contact face
ZC = -FLOOR_ABOVE_FACE
a = np.sqrt(R ** 2 - (BASE_T - ZC) ** 2)         # cap base radius

# closed profile in (r, z), counter-clockwise, from the axis at the bottom
prof = [(0.0, 0.0), (BASE_D / 2, 0.0), (BASE_D / 2, BASE_T), (a, BASE_T)]
for phi in np.linspace(np.arcsin(a / R), 0, 40)[1:]:
    prof.append((R * np.sin(phi), ZC + R * np.cos(phi)))
prof = np.array(prof)
N = 192
th = np.linspace(0, 2 * np.pi, N + 1)[:-1]


def P(r, z, t):
    return np.array([r * np.cos(t), r * np.sin(t), z])


tris = []
for k in range(len(prof) - 1):
    (r0, z0), (r1, z1) = prof[k], prof[k + 1]
    for j in range(N):
        t0, t1 = th[j], th[(j + 1) % N]
        a0, a1, b0, b1 = P(r0, z0, t0), P(r0, z0, t1), P(r1, z1, t0), P(r1, z1, t1)
        if r0 > 1e-9:
            tris.append((a0, a1, b1))
        if r1 > 1e-9:
            tris.append((a0, b1, b0))


def write_stl(path, tris):
    with open(path, "wb") as f:
        f.write(b"dome_puck".ljust(80, b" ")); f.write(struct.pack("<I", len(tris)))
        for v0, v1, v2 in tris:
            n = np.cross(v1 - v0, v2 - v0); n = n / (np.linalg.norm(n) or 1)
            f.write(struct.pack("<12fH", *n, *v0, *v1, *v2, 0))


# orientation check: outward normals -> positive signed volume
vol = sum(np.dot(v0, np.cross(v1, v2)) for v0, v1, v2 in tris) / 6
assert vol > 0, "inverted mesh"
for o in OUT:
    o.mkdir(exist_ok=True)
    write_stl(o / "stand_dome_puck_d30_R11.4.stl", tris)
print(f"R = {R:.1f} mm, cap base d{2 * a:.1f}, apex {BASE_T + CAP_H:.1f} mm above pocket floor, "
      f"volume {vol:.0f} mm3 (~{vol / 1000 * 1.24:.1f} g PLA), {len(tris)} triangles")
