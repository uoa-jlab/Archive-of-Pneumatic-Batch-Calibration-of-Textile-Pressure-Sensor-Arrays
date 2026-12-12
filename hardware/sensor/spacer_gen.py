#!/usr/bin/env python3
"""
spacer_gen.py — generate the perforated spacer for the 5x7 embroidered sensor.

Nominal geometry from test_matrix_5_by_7_{rows,cols}.pes:
  pitch 20.0 mm, pad 4.0 mm, trace 4.0 mm wide, 7 sensing columns x 5 rows,
  one wiring pad per trace at +17.9 mm (rows) / -18.0 mm (cols) outside the grid.

The fabric relaxes off the hoop, so the stitched grid drifts from nominal.
Three modes, in increasing fidelity:

  nominal    uniform 20 mm pitch (use only before the fabric is measured)
  --spans    caliper: corner-to-corner spans -> affine scale + skew
  --measured every pad centre, from measure_pads.py -> exact per-hole placement

--measured also aligns the two layers (Kabsch, mirror-aware) to report the
fabric-to-fabric mismatch, which is what actually sets the minimum hole size.

  python3 spacer_gen.py
  python3 spacer_gen.py --spans 118.6 79.1 118.9 79.4
  python3 spacer_gen.py --measured rows_pads.csv cols_pads.csv
"""
from __future__ import annotations
import argparse, csv, struct
from pathlib import Path

import numpy as np

OUT = Path(__file__).parent

PITCH = 20.0
NCOL, NROW = 7, 5
PAD = 4.0            # embroidered pad
TRACE = 4.0          # 3 lines at 2 mm spacing
WIRE_DX, WIRE_DY = 17.9, 18.0
THICK = 1.0          # sets the deflection-well depth — the critical dimension
ALIGN_ERR = 0.5      # how well you can centre the spacer by eye through a hole
MARGIN = 12.0        # sheet border beyond the outermost feature


# ───────────────────────── hole grids ─────────────────────────
def grid_nominal():
    return np.array([[c * PITCH, r * PITCH] for r in range(NROW)
                     for c in range(NCOL)], float)


def grid_spans(sx_mm, sy_mm):
    """Scale the nominal grid so its corner-to-corner spans match measurement."""
    kx, ky = sx_mm / ((NCOL - 1) * PITCH), sy_mm / ((NROW - 1) * PITCH)
    g = grid_nominal()
    return g * [kx, ky], (kx, ky)


def read_pads(path):
    xs = {}
    with open(path) as f:
        for row in csv.DictReader(f):
            xs[(int(row["col"]), int(row["row"]))] = (float(row["x_mm"]),
                                                      float(row["y_mm"]))
    return np.array([xs[(c, r)] for r in range(NROW) for c in range(NCOL)], float)


# ───────────────────── layer-to-layer mismatch ─────────────────────
def kabsch(A, B):
    """Best rigid (rotate+translate, no scale) fit of B onto A. Returns residuals."""
    Ac, Bc = A - A.mean(0), B - B.mean(0)
    U, _, Vt = np.linalg.svd(Bc.T @ Ac)
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    R = Vt.T @ np.diag([1, d]) @ U.T
    return np.linalg.norm(Ac - Bc @ R.T, axis=1)


def mismatch(A, B):
    """B may be mirrored — 布2 is flipped over when it goes on top."""
    direct = kabsch(A, B)
    mirror = kabsch(A, B * [-1, 1])
    if mirror.max() < direct.max():
        return mirror, True
    return direct, False


# ───────────────────────── writers ─────────────────────────
def write_svg(path, W, H, holes, sizes, wires):
    def fy(y):
        return H - y
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.2f}mm" '
         f'height="{H:.2f}mm" viewBox="0 0 {W:.2f} {H:.2f}">',
         f'<rect x="0" y="0" width="{W:.2f}" height="{H:.2f}" fill="none" '
         f'stroke="#000" stroke-width="0.2"/>']
    for (cx, cy), s in zip(holes, sizes):
        p.append(f'<rect x="{cx-s/2:.3f}" y="{fy(cy+s/2):.3f}" width="{s:.3f}" '
                 f'height="{s:.3f}" rx="1" fill="none" stroke="#000" '
                 f'stroke-width="0.2"/>')
    for wx, wy in wires:      # construction reference — delete after import
        p.append(f'<rect x="{wx-PAD/2:.3f}" y="{fy(wy+PAD/2):.3f}" width="{PAD}" '
                 f'height="{PAD}" fill="none" stroke="#c00" stroke-width="0.15" '
                 f'stroke-dasharray="1 1"/>')
    p.append('</svg>')
    path.write_text("\n".join(p))


def write_stl(path, W, H, holes, sizes, thick):
    """Watertight extrusion: subdivide on every hole edge so each cell is wholly
    in or out, then emit faces per solid cell and walls only on real boundaries."""
    rects = [(cx-s/2, cx+s/2, cy-s/2, cy+s/2)
             for (cx, cy), s in zip(holes, sizes)]
    xs = sorted({0.0, W} | {v for r in rects for v in r[:2]})
    ys = sorted({0.0, H} | {v for r in rects for v in r[2:]})

    def solid(i, j):
        if not (0 <= i < len(xs)-1 and 0 <= j < len(ys)-1):
            return False
        mx, my = (xs[i]+xs[i+1])/2, (ys[j]+ys[j+1])/2
        return not any(x0 < mx < x1 and y0 < my < y1 for x0, x1, y0, y1 in rects)

    tris = []
    def quad(a, b, c, d):
        tris.append((a, b, c)); tris.append((a, c, d))

    for j in range(len(ys)-1):
        for i in range(len(xs)-1):
            if not solid(i, j):
                continue
            x0, x1, y0, y1 = xs[i], xs[i+1], ys[j], ys[j+1]
            quad((x0,y0,thick),(x1,y0,thick),(x1,y1,thick),(x0,y1,thick))
            quad((x0,y0,0.0),(x0,y1,0.0),(x1,y1,0.0),(x1,y0,0.0))
            if not solid(i, j-1): quad((x0,y0,0.0),(x1,y0,0.0),(x1,y0,thick),(x0,y0,thick))
            if not solid(i, j+1): quad((x1,y1,0.0),(x0,y1,0.0),(x0,y1,thick),(x1,y1,thick))
            if not solid(i-1, j): quad((x0,y1,0.0),(x0,y0,0.0),(x0,y0,thick),(x0,y1,thick))
            if not solid(i+1, j): quad((x1,y0,0.0),(x1,y1,0.0),(x1,y1,thick),(x1,y0,thick))

    with path.open("wb") as f:
        f.write(b"\0"*80); f.write(struct.pack("<I", len(tris)))
        for a, b, c in tris:
            u = np.subtract(b, a); v = np.subtract(c, a)
            n = np.cross(u, v); ln = np.linalg.norm(n) or 1.0
            f.write(struct.pack("<3f", *(n/ln)))
            for p in (a, b, c):
                f.write(struct.pack("<3f", *p))
            f.write(b"\0\0")
    return len(tris)


def patch_window(hole):
    """Patch must still cover the 4 mm pad at its worst position in the hole."""
    return hole/2 + 2, hole - 0.5


# ───────────────────────── build ─────────────────────────
def emit(name, g, hole, kx=1.0, ky=1.0):
    wires = [[g[r*NCOL + NCOL-1][0] + WIRE_DX*kx, g[r*NCOL][1]] for r in range(NROW)]
    wires += [[g[c][0], g[c][1] - WIRE_DY*ky] for c in range(NCOL)]
    wires = np.array(wires, float)

    allpts = np.vstack([g, wires])
    lo = allpts.min(0) - MARGIN
    hi = allpts.max(0) + MARGIN
    g = g - lo
    wires = wires - lo
    W, H = float(hi[0]-lo[0]), float(hi[1]-lo[1])

    sizes = [hole]*len(g)
    write_svg(OUT/f"{name}.svg", W, H, g, sizes, wires)
    n = write_stl(OUT/f"{name}.stl", W, H, g, sizes, THICK)

    lo_p, hi_p = patch_window(hole)
    print(f"\n{name}")
    print(f"  sheet      {W:.1f} x {H:.1f} x {THICK} mm")
    print(f"  hole       {hole:.1f} mm square  x{len(g)}")
    print(f"  hole(1,1)  ({g[0][0]:.2f}, {g[0][1]:.2f}) from lower-left")
    print(f"  patch      {lo_p:.1f}-{hi_p:.1f} mm  (aim {(lo_p+hi_p)/2:.1f})")
    print(f"  -> {name}.svg, {name}.stl ({n} tris)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spans", nargs=4, type=float, metavar=("RX","RY","CX","CY"),
                    help="measured corner-to-corner spans, mm: rows-x rows-y cols-x cols-y")
    ap.add_argument("--measured", nargs=2, metavar=("ROWS_CSV","COLS_CSV"),
                    help="per-pad centres from measure_pads.py")
    ap.add_argument("--hole", type=float, default=None, help="override hole size")
    a = ap.parse_args()

    delta = None
    if a.measured:
        A, B = read_pads(a.measured[0]), read_pads(a.measured[1])
        res, mirrored = mismatch(A, B)
        delta = float(res.max())
        print(f"layer alignment ({'mirrored' if mirrored else 'direct'}):")
        print(f"  fabric-to-fabric mismatch  rms {res.mean():.2f}  max {delta:.2f} mm")
        print(f"  effective pad overlap at worst node: "
              f"{max(0.0, PAD-delta):.2f} x {PAD:.1f} mm "
              f"({max(0.0,(PAD-delta)/PAD)*100:.0f} % of nominal)")
        g = A - A.min(0)
        kx = ky = 1.0
    elif a.spans:
        rx, ry, cx, cy = a.spans
        g, (kx, ky) = grid_spans(rx, ry)
        print(f"rows layer scale  x {kx:.4f}  y {ky:.4f}")
        print(f"cols layer scale  x {cx/((NCOL-1)*PITCH):.4f}  "
              f"y {cy/((NROW-1)*PITCH):.4f}")
        delta = max(abs(rx-cx), abs(ry-cy))
        print(f"  span difference between layers: {delta:.2f} mm "
              f"(upper bound on the mismatch after best-fit alignment)")
    else:
        g, kx, ky = grid_nominal(), 1.0, 1.0
        print("NOMINAL geometry — fabric not yet measured, holes may not line up")

    if a.hole is not None:
        hole = a.hole
    else:
        need_align = PAD + 2*ALIGN_ERR
        need_layer = TRACE + 2*(delta if delta else 0.0)
        hole = max(8.0, np.ceil(max(need_align, need_layer)*2)/2)
        print(f"\nhole sizing: pad+alignment needs {need_align:.1f}, "
              f"trace+mismatch needs {need_layer:.1f}  ->  {hole:.1f} mm")

    emit("spacer_5x7", g, hole, kx, ky)
    emit("spacer_5x7_holetest", g, hole + 4.0, kx, ky)


if __name__ == "__main__":
    main()
