#!/usr/bin/env python3
"""
measure_pads.py — find the real pad centres on a scanned embroidered layer.

The fabric relaxes when it comes off the hoop, so the stitched grid no longer
matches the .pes nominal (20.00 mm pitch). This reads a flatbed scan and
reports where the 35 pads actually are, so the spacer can be cut to match.

Why it works: the traces are three 2 mm-spaced lines (gappy), while each pad is
a solid 4 x 4 mm fill. Box-filtering the binary image for local fill density
therefore peaks on the pads and not on the trace between them.

Usage
  python3 measure_pads.py scan_rows.png --dpi 600 --out rows
  python3 measure_pads.py scan_cols.png --dpi 600 --out cols --cols 7 --rows 5

Writes <out>_pads.csv (col,row,x_mm,y_mm) and <out>_overlay.png — ALWAYS open
the overlay and check all 35 marks landed on pads before trusting the numbers.
"""
from __future__ import annotations
import argparse, csv, sys
from pathlib import Path

import cv2
import numpy as np

PAD_MM = 4.0          # nominal pad, from the .pes
NOM_PITCH = 20.0


def load_gray(path, dpi):
    img = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if img is None:
        sys.exit(f"cannot read {path}")
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return img, g, dpi / 25.4          # px per mm


def binarize(g):
    """Return thread=255 mask, trying both polarities and keeping the one whose
    coverage is plausible for a sparse stitched pattern (5-40 %)."""
    g = cv2.GaussianBlur(g, (5, 5), 0)
    _, dark = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
    _, light = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    best, frac_best = None, None
    for name, m in (("dark-on-light", dark), ("light-on-dark", light)):
        f = float((m > 0).mean())
        if 0.05 <= f <= 0.40 and (frac_best is None or f < frac_best):
            best, frac_best = (name, m), f
    if best is None:                    # fall back to whichever is sparser
        best = ("dark-on-light", dark) if (dark > 0).mean() < (light > 0).mean() \
               else ("light-on-dark", light)
        frac_best = float((best[1] > 0).mean())
    print(f"  polarity: {best[0]}  (thread coverage {frac_best*100:.1f} %)")
    return best[1]


def find_pads(mask, pxmm, ncol, nrow):
    k = max(3, int(round(PAD_MM * pxmm)) | 1)
    dens = cv2.blur((mask > 0).astype(np.float32), (k, k))

    # non-maximum suppression at ~3/4 pitch so neighbours can't both win
    r = max(3, int(round(NOM_PITCH * 0.75 * pxmm)) | 1)
    localmax = cv2.dilate(dens, np.ones((r, r), np.uint8))
    cand = np.argwhere((dens >= localmax - 1e-6) & (dens > 0.45))
    if len(cand) == 0:
        sys.exit("no pad candidates — check the scan contrast")

    # keep the strongest ncol*nrow, greedily enforcing the spacing
    order = sorted(cand, key=lambda p: -dens[p[0], p[1]])
    keep = []
    minsep = NOM_PITCH * 0.6 * pxmm
    for y, x in order:
        if all((y - Y) ** 2 + (x - X) ** 2 > minsep ** 2 for Y, X in keep):
            keep.append((y, x))
        if len(keep) == ncol * nrow:
            break
    return [(float(x), float(y)) for y, x in keep], dens


def to_grid(pts, ncol, nrow):
    """Sort scattered points into nrow bands of ncol, top-to-bottom."""
    if len(pts) != ncol * nrow:
        print(f"  ! found {len(pts)} pads, expected {ncol*nrow} — "
              f"check the overlay and rescan if marks are missing")
    pts = sorted(pts, key=lambda p: p[1])
    bands, out = [], []
    per = max(1, len(pts) // nrow)
    for i in range(0, len(pts), per):
        bands.append(sorted(pts[i:i + per], key=lambda p: p[0]))
    for r, band in enumerate(bands):
        for c, (x, y) in enumerate(band):
            out.append((c, r, x, y))
    return out


def report(grid, pxmm, ncol, nrow):
    xs = np.full((nrow, ncol), np.nan)
    ys = np.full((nrow, ncol), np.nan)
    for c, r, x, y in grid:
        if r < nrow and c < ncol:
            xs[r, c], ys[r, c] = x / pxmm, y / pxmm
    span_x = np.nanmean(xs[:, -1] - xs[:, 0])
    span_y = np.nanmean(ys[-1, :] - ys[0, :])
    nom_x, nom_y = (ncol - 1) * NOM_PITCH, (nrow - 1) * NOM_PITCH
    print(f"  x span {span_x:7.2f} mm  (nominal {nom_x})  scale {span_x/nom_x:.4f}")
    print(f"  y span {span_y:7.2f} mm  (nominal {nom_y})  scale {span_y/nom_y:.4f}")
    d1 = np.hypot(xs[-1, -1] - xs[0, 0], ys[-1, -1] - ys[0, 0])
    d2 = np.hypot(xs[-1, 0] - xs[0, -1], ys[-1, 0] - ys[0, -1])
    print(f"  diagonals {d1:.2f} / {d2:.2f} mm  -> skew {abs(d1-d2):.2f} mm")
    dx = np.diff(xs, axis=1).ravel()
    dy = np.diff(ys, axis=0).ravel()
    print(f"  pitch x {np.nanmean(dx):.3f} +/- {np.nanstd(dx):.3f} mm"
          f"   pitch y {np.nanmean(dy):.3f} +/- {np.nanstd(dy):.3f} mm")
    if max(np.nanstd(dx), np.nanstd(dy)) > 0.3:
        print("  ! pitch varies across the array — distortion is NOT a uniform"
              " scale; the spacer must use the per-pad positions")
    return xs, ys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--dpi", type=float, required=True)
    ap.add_argument("--cols", type=int, default=7)
    ap.add_argument("--rows", type=int, default=5)
    ap.add_argument("--out", default="pads")
    a = ap.parse_args()

    img, g, pxmm = load_gray(a.image, a.dpi)
    print(f"{a.image}: {img.shape[1]}x{img.shape[0]} px @ {a.dpi} dpi "
          f"= {img.shape[1]/pxmm:.1f} x {img.shape[0]/pxmm:.1f} mm")
    mask = binarize(g)
    pts, dens = find_pads(mask, pxmm, a.cols, a.rows)
    grid = to_grid(pts, a.cols, a.rows)
    report(grid, pxmm, a.cols, a.rows)

    out = Path(a.image).parent / f"{a.out}_pads.csv"
    with out.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["col", "row", "x_mm", "y_mm"])
        for c, r, x, y in grid:
            w.writerow([c, r, f"{x/pxmm:.3f}", f"{y/pxmm:.3f}"])

    ov = img.copy()
    rad = int(PAD_MM * pxmm / 2)
    for c, r, x, y in grid:
        cv2.rectangle(ov, (int(x-rad), int(y-rad)), (int(x+rad), int(y+rad)),
                      (0, 0, 255), max(1, int(pxmm * 0.15)))
        cv2.putText(ov, f"{c},{r}", (int(x+rad+2), int(y)),
                    cv2.FONT_HERSHEY_SIMPLEX, pxmm*0.035, (255, 0, 0),
                    max(1, int(pxmm*0.06)))
    ovp = Path(a.image).parent / f"{a.out}_overlay.png"
    cv2.imwrite(str(ovp), ov)
    print(f"  -> {out.name}, {ovp.name}")


if __name__ == "__main__":
    main()
