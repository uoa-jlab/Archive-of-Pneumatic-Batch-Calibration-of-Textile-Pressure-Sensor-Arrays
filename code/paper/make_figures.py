#!/usr/bin/env python3
"""Figures + key numbers for the E-Textiles 2026 full-paper revision (IEEE two-column).

  python make_figures.py        -> results/figures/*.pdf|png, results/numbers.json

All data come from data/raw and data/processed of this repository (see
docs/experiment_log.md). Pressures are chamber gauge pressures from the MPXV5050GP
after the 2026-09-25 supply-wiring fix (zero reading 0.384 kPa). Conductance G in uS from
the TIA readout (Rfb 8.2 kOhm, V = V0 + c1 G + c2 G^2). Rows 0,2,3,4 are analysed (row 1
excluded: r1c6 short leaks into the row through the GPIO45 pull-down).
"""
import csv, json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch, Polygon

HERE = Path(__file__).parent
D = HERE.parents[1]                               # repository root
R = D / "data/raw"
PROC = D / "data/processed"
FIG = D / "results/figures"; FIG.mkdir(parents=True, exist_ok=True)
KEEP = [i for i in range(35) if not 7 <= i < 14]
NUM = {}
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
                     "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8, "legend.fontsize": 7,
                     "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.linewidth": 0.6,
                     "lines.linewidth": 1.0, "savefig.dpi": 300, "pdf.fonttype": 42})
W1, W2 = 3.5, 7.16          # IEEE column / page width (in)
C = ["#46505a", "#9a6b5e", "#6f8566", "#7d7290", "#b39a6e", "#5f8686", "#8c8c8c"]   # muted: slate, brick, sage, mauve, ochre, teal, grey


def save(fig, name):
    fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight"); fig.savefig(FIG / f"{name}.png", bbox_inches="tight")
    plt.close(fig)


# ----------------------------------------------------------------------------- data helpers
def plateaus(label, direction="up"):
    out = {}
    for r in csv.DictReader(open(PROC / f"{label}_plateaus.csv")):
        if r["dir"] != direction:
            continue
        out[float(r["target_gauge"])] = (float(r["gauge_mean"]), float(r["ripple"]),
                                         np.array([float(r[f"G{i}"]) if r[f"G{i}"] else np.nan for i in range(35)]))
    return out


EVENTS = [(float(r[0]), r[1]) for r in list(csv.reader(open(R / "events.csv")))[1:]]


def ev_time(prefix, last=True):
    ts = [t for t, l in EVENTS if l.startswith(prefix)]
    return ts[-1] if last else ts[0]


def read_stream(t0, t1):
    with open(R / "stream.csv", "rb") as f:
        f.seek(0, 2); lo, hi = 0, f.tell()
        while hi - lo > 2_000_000:
            mid = (lo + hi) // 2; f.seek(mid); f.readline(); x = f.readline().split(b",")
            try:
                t = float(x[0])
            except ValueError:
                lo = mid; continue
            lo, hi = (mid, hi) if t < t0 else (lo, mid)
        f.seek(lo); f.readline(); T, V = [], []
        for ln in f:
            x = ln.split(b",")
            if len(x) < 38 or not x[0][:1].isdigit():
                continue
            t = float(x[0])
            if t > t1:
                break
            if t >= t0:
                T.append(t); V.append([float(v) for v in x[3:38]])
    return np.array(T), np.array(V)


F1 = json.load(open(PROC / "r01b_adc1_fit.json")); F2 = json.load(open(PROC / "r01b_adc2_fit.json"))
C1 = np.array([F1["c1"]] * 21 + [F2["c1"]] * 14); C2 = np.array([F1["c2"]] * 21 + [F2["c2"]] * 14)


def mv2g(dv, i=None):
    c1, c2 = (C1, C2) if i is None else (C1[i], C2[i])
    return (-c1 + np.sqrt(np.clip(c1 ** 2 + 4 * c2 * dv, 0, None))) / (2 * c2)


def pad(i):
    return f"r{i // 7}c{i % 7}"


# ----------------------------------------------------------------------------- calibration model
INST1 = ["L2B2", "L2B3b", "L2B4", "L2B5"]
MAIN = {"#1": "L2B5", "#2": "L3I2", "#3": "L3I3", "#4": "L3I4", "#6": "L3I6"}
EVAL = [6.0, 7.0, 8.0, 9.0, 10.5, 12.0, 13.5, 15.0, 16.5, 18.0, 19.0, 20.0]
BAD = {("L3I6", 7.0): [r * 7 + 6 for r in range(5)]}       # verified FPC open (scan_contacts.py)


def P(label):
    d = plateaus(label)
    for (lab, tg), idx in BAD.items():
        if lab == label and tg in d:
            d[tg][2][idx] = np.nan
    return d


def fit(labels, pooled=False):
    co, xs, ys = {}, [], []
    for i in KEEP:
        x, y = [], []
        for l in labels:
            for tg, (pg, _, G) in P(l).items():
                if 3.0 <= tg <= 20.0 and np.isfinite(G[i]) and G[i] > 0:
                    x.append(np.sqrt(G[i])); y.append(pg)
        xs += x; ys += y
        if len(x) >= 6:
            co[i] = np.polyfit(x, y, 2)
    if pooled:
        c = np.polyfit(xs, ys, 2); co = {i: c for i in KEEP}
    return co


def predict(co, labels):
    rows = []
    for l in labels:
        for tg, (pg, _, G) in P(l).items():
            if tg in EVAL:
                for i, c in co.items():
                    if np.isfinite(G[i]) and G[i] > 0:
                        rows.append((l, tg, pg, i, float(np.polyval(c, np.sqrt(G[i])))))
    return rows


def summarize(rows):
    a = np.array([(r[1], r[2], r[4]) for r in rows])
    e = a[:, 2] - a[:, 1]
    per = {tg: float(np.median(np.abs(e[a[:, 0] == tg]) / a[a[:, 0] == tg, 1]) * 100) for tg in EVAL if (a[:, 0] == tg).any()}
    return {"med_abs_kPa": float(np.median(np.abs(e))), "med_abs_pct": float(np.median(np.abs(e) / a[:, 1]) * 100),
            "rmse_kPa": float(np.sqrt(np.mean(e ** 2))), "bias_kPa": float(np.mean(e)), "n": int(len(a)), "per_level_pct": per}


targets = ["L3I2", "L3I3", "L3I4", "L3I6"]
rows_0 = predict(fit(INST1, pooled=True), targets)
# every fit/test split that the data allow, so each error can be reported as mean +- SD over splits
import itertools
from scipy import stats as sst
I1 = ["L2B2", "L2B3b", "L2B4", "L2B5", "L2B6b"]                       # installation 1, five sweeps
WARM = {"L2B5": "L2Br1", "L3I2": "L3I2w", "L3I3": "L3I3w", "L3I4": "L3I4w", "L3I6": "L3I6w"}
SPL = {"A": [(list(c), [x for x in I1 if x not in c]) for c in itertools.combinations(I1, 3)],   # any 3 -> other 2
       "B": [(INST1, [t]) for t in targets],                                                     # install 1 -> 2..5
       "C": [([v for v in MAIN.values() if v != l], [l]) for l in MAIN.values()],                # leave one out
       "0": [(INST1, [t]) for t in targets]}                                                     # pooled curve
split_rows = {k: [predict(fit(f, pooled=(k == "0")), t) for f, t in v] for k, v in SPL.items()}
rows_0, rows_A, rows_B, rows_C = [sum(split_rows[k], []) for k in ("0", "A", "B", "C")]


def ms(v):
    v = np.array(v, float)
    return {"mean": float(v.mean()), "sd": float(v.std(ddof=1)) if len(v) > 1 else None,
            "min": float(v.min()), "max": float(v.max()), "n_splits": int(len(v))}


def mpct(f, t):
    return summarize(predict(fit(f), t))["med_abs_pct"]


NUM["calibration"] = {"0_no_perpad": summarize(rows_0), "A_within_install": summarize(rows_A),
                      "B_across_installs": summarize(rows_B), "C_leave_one_install_out": summarize(rows_C)}
for k, name in (("0", "0_no_perpad"), ("A", "A_within_install"), ("B", "B_across_installs"),
                ("C", "C_leave_one_install_out")):
    NUM["calibration"][name]["over_splits_pct"] = ms([summarize(r)["med_abs_pct"] for r in split_rows[k]])
# matched design: every comparison fitted on ONE sweep
mains = list(MAIN.values())
pw = [mpct([f], [t]) for f in I1 for t in I1 if f != t]
pa = [mpct([f], [t]) for f in mains for t in mains if f != t]
wm = [mpct([WARM[l]], [l]) for l in mains]
into = [float(np.mean([mpct([f], [l]) for f in mains if f != l])) for l in mains]
NUM["paired_one_sweep"] = {"within_install1_sweep_pairs": ms(pw), "across_install_pairs": ms(pa),
                           "within_warmup_to_main": ms(wm), "per_install_within_vs_across_into": list(zip(wm, into)),
                           "installs_within_lower": int(sum(w < a for w, a in zip(wm, into))),
                           "wilcoxon_p": float(sst.wilcoxon(wm, into).pvalue)}

# ----------------------------------------------------------------------------- heterogeneity (install #1)
het = {}
for tg in (6.0, 10.5, 15.0, 20.0):
    G = P("L2B5")[tg][2][KEEP]; G = G[np.isfinite(G) & (G > 0)]
    het[tg] = {"cv_pct": float(G.std(ddof=1) / G.mean() * 100), "max_min": float(G.max() / G.min()), "n": int(len(G))}
    rb = [r for r in rows_B if r[1] == tg]
    pp = np.array([r[4] for r in rb]); het[tg]["post_cal_cv_pct"] = float(pp.std(ddof=1) / pp.mean() * 100)
NUM["heterogeneity_install1_L2B5"] = het

# ----------------------------------------------------------------------------- repeatability
rep = {}
for tg in (6.0, 10.5, 15.0, 20.0):
    Mw = np.array([P(l)[tg][2] for l in INST1]); Ma = np.array([P(l)[tg][2] for l in MAIN.values()])
    def padcv(M):
        M = M[:, KEEP]; ok = np.all(np.isfinite(M) & (M > 0), 0); M = M[:, ok]
        return float(np.median(M.std(0, ddof=1) / M.mean(0)) * 100)
    pg = np.array([P(l)[tg][0] for l in INST1 + ["L2B6b"]]); rip = np.array([P(l)[tg][1] for l in INST1])
    rep[tg] = {"pad_cv_G_within_pct": padcv(Mw), "pad_cv_G_across_pct": padcv(Ma),
               "chamber_gauge_sd_kPa": float(pg.std(ddof=1)), "ripple_kPa": float(np.median(rip)),
               "p_err_within_pct": NUM["calibration"]["A_within_install"]["per_level_pct"].get(tg),
               "p_err_across_pct": NUM["calibration"]["B_across_installs"]["per_level_pct"].get(tg)}
# frame noise: std of r2c2 over the last 10 s of L2B5 @ 10.5 kPa (sensor + readout noise)
te = ev_time("L2B5 end up 10.5"); T, V = read_stream(te - 10, te)
sd_mv = np.median(V[:, KEEP].std(0)); NUM["frame_noise_mV_median"] = float(sd_mv)
NUM["repeatability"] = rep

# ----------------------------------------------------------------------------- cross-day (L4, install #8 untouched ~12.5 h)
if (PROC / "L4p_plateaus.csv").exists():
    cd = {}
    co8 = fit(["L3I8"])
    for lab in ("L4p", "L4r"):
        rows = predict(co8, [lab]); cd[f"calib_L3I8_to_{lab}"] = summarize(rows)
    for tg in (6.0, 10.5, 15.0, 20.0):
        a8, a4 = P("L3I8")[tg][2][KEEP], P("L4p")[tg][2][KEEP]; ar = P("L4r")[tg][2][KEEP]
        ok = np.isfinite(a8) & np.isfinite(a4) & (a8 > 0) & (a4 > 0)
        d = np.abs(a4[ok] - a8[ok]) / ((a4[ok] + a8[ok]) / 2)
        okr = np.isfinite(a8) & np.isfinite(ar) & (a8 > 0) & (ar > 0)
        cd[tg] = {"cv_G_pct": float(np.median(d) / np.sqrt(2) * 100), "median_abs_change_pct": float(np.median(d) * 100),
                  "field_median_change_pct": float((np.median(a4[ok]) / np.median(a8[ok]) - 1) * 100),
                  "rested_vs_prev_field_change_pct": float((np.median(ar[okr]) / np.median(a8[okr]) - 1) * 100),
                  "p_err_nextday_pct": cd["calib_L3I8_to_L4p"]["per_level_pct"].get(tg)}
    NUM["cross_day"] = cd

# ----------------------------------------------------------------------------- Fig: sensor (cross-section, layout, scan)
from PIL import Image
SD = D / "hardware/sensor"
PXMM = 600 / 25.4
fig = plt.figure(figsize=(W1, 3.0))
gsn = fig.add_gridspec(2, 2, height_ratios=[0.8, 1.15], width_ratios=[1, 1.08], hspace=0.25, wspace=0.06)
ax1 = fig.add_subplot(gsn[0, :]); ax2 = fig.add_subplot(gsn[1, 0]); ax3 = fig.add_subplot(gsn[1, 1])
stack = [("Bottom textile: read-line pads (analog)", 0.55, "#d9c9a3"),
         ("Perforated PETG spacer 0.8 mm, 8×8 mm holes", 0.8, "#dde3e8"),
         ("Piezoresistive fabric", 0.35, "#555555"),
         ("Top textile: select-line pads", 0.55, "#d9c9a3")]
y = 0; hole_x = [8, 28, 48]
for name, t, col in stack:
    if "spacer" in name:
        xs = [0] + sum([[x - 4, x + 4] for x in hole_x], []) + [56]
        for a_, b_ in zip(xs[0::2], xs[1::2]):
            ax1.add_patch(Rectangle((a_, y), b_ - a_, t, fc=col, ec="k", lw=0.4))
    else:
        ax1.add_patch(Rectangle((0, y), 56, t, fc=col, ec="k", lw=0.4))
    ax1.text(57.5, y + t / 2, name, va="center", fontsize=6)
    y_prev = y; y += t
    if name.startswith("Bottom"):
        for x in hole_x:
            ax1.add_patch(Rectangle((x - 2, y), 4, 0.1, fc="#a38c67", ec="k", lw=0.3))
    if name.startswith("Top"):
        for x in hole_x:
            ax1.add_patch(Rectangle((x - 2, y_prev - 0.1), 4, 0.1, fc="#a38c67", ec="k", lw=0.3))
ax1.text(57.5, -0.35, "layers bonded with double-sided tape", fontsize=5.5, style="italic")
ax1.annotate("", xy=(8, -0.3), xytext=(28, -0.3), arrowprops=dict(arrowstyle="<->", lw=0.6))
ax1.text(18, -0.75, "pitch 19.6 mm", ha="center", fontsize=6)
ax1.annotate("", xy=(-1.5, 0), xytext=(-1.5, y), arrowprops=dict(arrowstyle="<->", lw=0.6))
ax1.text(-2.5, y / 2, "3.60 mm", ha="right", va="center", fontsize=6)
ax1.set_xlim(-11, 112); ax1.set_ylim(-1.1, y + 0.3); ax1.axis("off")
ax1.set_title("(a) Cross-section of one row (thickness not to scale)")
for r in range(5):
    for c in range(7):
        x, yy = c * 19.6, r * 19.6
        ax2.add_patch(Rectangle((x - 4, yy - 4), 8, 8, fc="#e3e7eb", ec=C[0], lw=0.4))
        ax2.add_patch(Rectangle((x - 2, yy - 2), 4, 4, fc="#a38c67", ec="none"))
    ax2.plot([-8, 6 * 19.6 + 8], [r * 19.6] * 2, color=C[1], lw=0.5, zorder=0)
    ax2.text(-11, r * 19.6, f"r{r}", ha="right", va="center", fontsize=6)
for c in range(7):
    ax2.plot([c * 19.6] * 2, [-8, 4 * 19.6 + 8], color=C[0], lw=0.5, zorder=0)
    ax2.text(c * 19.6, -12, f"c{c}", ha="center", va="top", fontsize=6)
ax2.set_aspect("equal"); ax2.axis("off"); ax2.set_title("(b) Layout: rows = read lines,\ncolumns = select lines", fontsize=6.5)
def line_tilt(im, box):
    """Tilt (deg, image coordinates) of the embroidered lines inside box: centers of the dark thread bands at two
    x positions, paired line by line (3 threads per line, pitch ~470 px at 600 dpi)."""
    Wf, Hf = im.size
    a = np.asarray(im.convert("L"), float)[int(box[1] * Hf):int(box[3] * Hf), int(box[0] * Wf):int(box[2] * Wf)]
    def centers(xf):
        xs = int(xf * a.shape[1]); prof = a[:, xs - 15:xs + 15].mean(1)
        idx = np.where(prof < np.percentile(prof, 8))[0]
        bands = [g.mean() for g in np.split(idx, np.where(np.diff(idx) > 20)[0] + 1) if len(g) > 3]
        lines = np.split(np.array(bands), np.where(np.diff(bands) > 250)[0] + 1)   # group the 3 threads of a line
        return np.array([l.mean() for l in lines]), xs
    ya, xa = centers(0.45); yb, xb = centers(0.85)
    assert len(ya) == len(yb), (ya, yb)
    return float(np.degrees(np.median(np.arctan2(yb - ya, xb - xa))))


def scan(ax, f, box, title):
    im = Image.open(SD / f).convert("RGB")
    tilt = line_tilt(im, box)                       # level the lines: rotate about the image center
    im = im.rotate(tilt, resample=Image.BICUBIC, fillcolor="white")
    NUM.setdefault("scan_tilt_deg", {})[f] = {"before": tilt, "after": line_tilt(im, box)}
    print(f"{f}: line tilt {tilt:+.2f} deg -> {NUM['scan_tilt_deg'][f]['after']:+.2f} deg after rotation")
    Wf, Hf = im.size
    x0, y0, x1, y1 = [int(v) for v in (box[0] * Wf, box[1] * Hf, box[2] * Wf, box[3] * Hf)]
    im = im.crop((x0, y0, x1, y1)); k = 1800 / im.size[0]; im = im.resize((1800, int(im.size[1] * k)))
    ax.imshow(im); ax.axis("off"); ax.set_title(title, fontsize=6.5)
    L = 20 * PXMM * k; hh = im.size[1]
    ax.plot([60, 60 + L], [hh - 60] * 2, color="k", lw=1.6); ax.text(60 + L / 2, hh - 90, "20 mm", ha="center", fontsize=5.5)
scan(ax3, "rows.png", (0.17, 0.09, 0.93, 0.70), "(c) Bottom textile (600 dpi scan):\nread lines, 3 threads each, with pads")
fig.subplots_adjust(left=0.02, right=0.98, top=0.95, bottom=0.02); save(fig, "fig_sensor")

# ----------------------------------------------------------------------------- Fig 1: platform
from matplotlib.patches import FancyArrowPatch
from PIL import Image
fig = plt.figure(figsize=(W1, 5.7))
gs = fig.add_gridspec(3, 1, height_ratios=[1.05, 1.25, 2.0], hspace=0.25)
a = fig.add_subplot(gs[0]); b = fig.add_subplot(gs[1]); c = fig.add_subplot(gs[2])
# (a) cross-section (mm, vertical exaggerated x2); labels on the right with leader lines
V = 2.0
def box(ax, x, y, w, h, fc, ec="k", lw=0.5, **kw):
    ax.add_patch(Rectangle((x, y * V), w, h * V, fc=fc, ec=ec, lw=lw, **kw))
box(a, -120, -4, 240, 4, "#bfbfbf"); box(a, -120, 0, 7.5, 41.4, "#bfbfbf"); box(a, 112.5, 0, 7.5, 41.4, "#bfbfbf")
# stack from the floor: sensor 3.6, loose bladder (drawn 1.4 thick), blocks 20 + 10 resting on it, gap h, lid
BT, B0 = 1.4, 3.6 + 1.4                               # bladder thickness (drawn), block bottom
LZ = B0 + 30 + 6.4                                    # lid underside
box(a, -120, LZ, 240, 4, "#a9adb6")
box(a, -112.5, B0, 225, 30, "#f2e6c9"); a.plot([-112.5, 112.5], [(B0 + 20) * V] * 2, color="k", lw=0.3, ls=":")
bx = [-112, -78, -72.9, 72.9, 78, 112]                # bladder drapes over the array edges onto the floor
a.add_patch(Polygon([(x, y * V) for x, y in zip(bx + bx[::-1], [0.3, 0.3, 3.6, 3.6, 0.3, 0.3] + [BT + 0.3, BT + 0.3, B0, B0, BT + 0.3, BT + 0.3])],
                    closed=True, fc="#d6b9a6", ec="k", lw=0.5))
box(a, -72.9, 0, 145.7, 3.6, "#7f7f7f")
a.annotate("", xy=(-45, (B0 + 30) * V), xytext=(-45, LZ * V), arrowprops=dict(arrowstyle="<->", lw=0.5, shrinkA=0, shrinkB=0))
a.text(-50, (B0 + 33.2) * V, "$h$", fontsize=6, va="center", ha="right")
for txt, yy, ty, xa in (("lid", LZ + 2, LZ + 5, 60), ("gap $h$ = 6.4 mm", B0 + 33.2, B0 + 33.2, 60),
                        ("spacer blocks 20 + 10 mm", B0 + 15, B0 + 15, 60),
                        ("PU bladder, 120 × 230 mm", 4.3, 8, 60),
                        ("sensor array, 3.6 mm", 1.8, 1, 40), ("chamber floor", -2, -7, 60)):
    a.annotate(txt, xy=(xa, yy * V), xytext=(128, ty * V), fontsize=5.3, va="center",
               arrowprops=dict(arrowstyle="-", lw=0.35, color="#555555"))
a.annotate("", xy=(-112.5, -9 * V), xytext=(112.5, -9 * V), arrowprops=dict(arrowstyle="<->", lw=0.5, shrinkA=0, shrinkB=0))
a.text(0, -13.5 * V, "inner 225 × 130 mm, 40 mm under the lid", fontsize=5.3, ha="center")
a.annotate("air", xy=(-112, 1.0 * V), xytext=(-150, 1.0 * V), fontsize=5.3, va="center", color=C[1],
           arrowprops=dict(arrowstyle="->", lw=0.6, color=C[1]))
a.set_xlim(-158, 215); a.set_ylim(-16 * V, 52 * V); a.axis("off")
a.set_title("(a) Chamber cross-section (vertical scale ×2)")
# (b) block diagram; boxes are plain rectangles with 0.075-0.08 gaps so arrow labels never touch a box
def blk(ax, x, y, w, h, t, fc, fs=4.5):
    ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec="k", lw=0.5))
    ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=fs, linespacing=1.15)
def arr(ax, p0, p1, col="k", ls="-", txt=None, at=None, ha="center", va="bottom"):
    ax.annotate("", xy=p1, xytext=p0, arrowprops=dict(arrowstyle="->", lw=0.6, color=col, ls=ls, shrinkA=0, shrinkB=0))
    if txt:
        tx, ty = at if at else ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2 + 0.015)
        ax.text(tx, ty, txt, fontsize=4.3, ha=ha, va=va, color=col)
PN, EL, RD = "#eee6e1", "#e2e6eb", "#e3e8e0"
H = 0.2; y1, y2, y3 = 0.72, 0.40, 0.08
X1, W1b, X2, W2b, X3, W3b, XC = 0.0, 0.18, 0.26, 0.24, 0.575, 0.17, 0.79
blk(b, X1, y1, W1b, H, "Compressor\nKOGANEI\nDPP-ATAD", PN)
blk(b, X2, y1, W2b, H, "Valve shield\nKOGANEI\nPMC-PT-AC4 (1 of 5)", PN)
blk(b, X1, y2, W1b, H, "Raspberry Pi\nREST API,\nsafety sequence", EL)
blk(b, X2, y2, W2b, H, "Arduino Uno\npulse control", EL)
blk(b, X3, y2, W3b, H, "MPXV5050GP\n5 V supply", EL)
blk(b, X1, y3, W1b, H, "PC\nset-points,\nlogging", RD)
blk(b, X2, y3, W2b, H, "ESP32-S3 readout\nboard (TIA)\n5×7 scan, 60 Hz", RD)
b.add_patch(Rectangle((XC, y3), 1 - XC, y1 + H - y3, fc="#f2f2f2", ec="k", lw=0.6))
b.text((XC + 1) / 2, y1 + H - 0.012, "Chamber", ha="center", va="top", fontsize=4.8, weight="bold")
blk(b, XC + 0.02, y1 - 0.02, 1 - XC - 0.04, 0.13, "PU bladder", "#d6b9a6")
blk(b, XC + 0.02, y3 + 0.03, 1 - XC - 0.04, 0.13, "sensor array", "#bfbfbf")
xm = (XC + 1) / 2
b.annotate("", xy=(xm, y3 + 0.16), xytext=(xm, y1 - 0.02), arrowprops=dict(arrowstyle="->", lw=0.6, color=C[1], shrinkA=0, shrinkB=0))
b.text(xm + 0.015, 0.43, "load", fontsize=4.3, color=C[1], va="center")
g1, g2 = (X1 + W1b + X2) / 2, (X2 + W2b + X3) / 2                      # centres of the two gaps
arr(b, (X1 + W1b, y1 + H / 2), (X2, y1 + H / 2), C[1], txt="air")
ya0, ya1 = y1 + H / 2, y1 + 0.045                                       # valve -> bladder air line
arr(b, (X2 + W2b, ya0), (XC + 0.02, ya1), C[1], txt="air", at=(g2, ya0 + 0.005))
xt = X3 + W3b / 2; yt = ya0 + (ya1 - ya0) * (xt - X2 - W2b) / (XC + 0.02 - X2 - W2b)
arr(b, (xt, yt), (xt, y2 + H), C[1], ls="--", txt="tap", at=(xt + 0.012, (yt + y2 + H) / 2), ha="left", va="center")
arr(b, (X3, y2 + H / 2), (X2 + W2b, y2 + H / 2), "k", txt="analog", at=(g2, y2 + H / 2 + 0.015))
arr(b, (X2 + W2b / 2, y2 + H), (X2 + W2b / 2, y1), "k", txt="valve", at=(X2 + W2b / 2 + 0.012, (y2 + H + y1) / 2), ha="left", va="center")
arr(b, (X2, y2 + H / 2), (X1 + W1b, y2 + H / 2), "k", txt="USB", at=(g1, y2 + H / 2 + 0.015))
arr(b, (X1 + W1b / 2, y2), (X1 + W1b / 2, y3 + H), "k", ls="--", txt="LAN", at=(X1 + W1b / 2 + 0.012, (y2 + y3 + H) / 2), ha="left", va="center")
arr(b, (XC + 0.02, y3 + 0.095), (X2 + W2b, y3 + 0.095), C[2], txt="FPC")
arr(b, (X2, y3 + H / 2), (X1 + W1b, y3 + H / 2), C[2], txt="Wi-Fi", at=(g1, y3 + H / 2 + 0.015))
b.set_xlim(-0.01, 1.01); b.set_ylim(0.05, 0.95); b.axis("off")
b.set_title("(b) Pressure control (brown: air path) and readout (green)")
# (c) photo
im = Image.open(D / "photos/setup_topview_IMG_6555.jpg"); im.thumbnail((1400, 1400))   # 2026-09-29, lid removed
c.imshow(im); c.axis("off"); c.set_title("(c) Set-up, top view with the lid removed")
LB = dict(fontsize=5.5, color="k", bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))
LN = dict(arrowstyle="-", lw=0.6, color=C[1], shrinkA=0, shrinkB=0)
c.text(300, 520, "bladder over the sensor", ha="center", va="center", **LB)
c.text(640, 1000, "spacer blocks 20 + 10 mm", ha="center", va="center", **LB)
c.annotate("lid", xy=(880, 682), xytext=(760, 630), ha="center", va="center", arrowprops=LN, **LB)
c.annotate("readout board", xy=(650, 840), xytext=(230, 840), ha="center", va="center", arrowprops=LN, **LB)
c.annotate("FPC", xy=(330, 250), xytext=(180, 180), ha="center", va="center", arrowprops=LN, **LB)
c.annotate("valve shield on Uno", xy=(640, 300), xytext=(440, 90), ha="center", va="center", arrowprops=LN, **LB)
c.annotate("Raspberry Pi", xy=(800, 230), xytext=(880, 60), ha="center", va="center", arrowprops=LN, **LB)
c.text(1030, 760, "compressor", ha="center", va="center", **LB)
c.text(1245, 990, "force gauge", ha="center", va="center", **LB)
save(fig, "fig_platform")

# ----------------------------------------------------------------------------- Fig: loading field (IMADA)
ratio = {  # contact / chamber pressure, 3 repeats averaged (docs/loading_field.md)
    10: [1.110, 0.970, 1.066, 1.158, 1.003, 1.008, 1.025, 0.899, 0.964],
    15: [1.161, 0.988, 1.063, 1.159, 0.948, 1.007, 1.063, 0.947, 0.889],
    20: [1.173, 0.996, 1.069, 1.156, 0.953, 1.015, 1.087, 0.958, 0.847],
    25: [1.165, 1.008, 1.077, 1.161, 0.971, 1.026, 1.117, 0.983, 0.823]}
NUM["field"] = {k: {"mean": float(np.mean(v)), "cv_pct": float(np.std(v, ddof=1) / np.mean(v) * 100),
                    "max_min": float(max(v) / min(v))} for k, v in ratio.items()}
fig, (a, b) = plt.subplots(2, 1, figsize=(W1, 3.3), gridspec_kw={"height_ratios": [1.35, 1]})
# chamber coordinates (mm, origin = chamber centre; x along the 225 mm length). IMADA positions: columns 1/3/5 ->
# x = -80/0/+80, rows T/M/B -> y = -35/0/+35 (make_imada_plate.py). Sensor cell centres: +-58.8 x +-39.2 (5x7, pitch 19.6).
a.add_patch(Rectangle((-112.5, -65), 225, 130, fill=False, ec="k", lw=0.8))
a.add_patch(Rectangle((-80 - 12, -35 - 12), 184, 94, fc="#f2f2f2", ec="#999999", lw=0.4, ls="--"))
for r in range(5):
    for c in range(7):
        a.plot(-58.8 + c * 19.6, -39.2 + r * 19.6, "s", ms=2.2, color="#a38c67")
a.add_patch(Rectangle((-58.8 - 2, -39.2 - 2), 117.6 + 4, 78.4 + 4, fill=False, ec="#a38c67", lw=0.6))
cm = matplotlib.colors.LinearSegmentedColormap.from_list("muted_div", ["#7d8fa3", "#f4f4f2", "#b3806f"]); norm = matplotlib.colors.Normalize(0.8, 1.2)
for k, (yy, xx) in enumerate([(y_, x_) for y_ in (-35, 0, 35) for x_ in (-80, 0, 80)]):
    v = ratio[20][k]
    a.add_patch(Circle((xx, yy), 9, fc=cm(norm(v)), ec="k", lw=0.4, zorder=3))
    a.text(xx, yy, f"{v:.2f}", ha="center", va="center", fontsize=5.5, zorder=4)
a.text(-108, 61, "chamber 225 × 130 mm", ha="left", va="top", fontsize=5.5)
a.text(-108, -61, "measured region (160 × 70 mm between gauge centres)", fontsize=5, color="#666666")
a.text(60.8, 49, "sensor cells", fontsize=5.5, color="#a38c67", ha="right", va="bottom")    # above the dashed region
a.set_xlim(-116, 116); a.set_ylim(-68, 68); a.set_aspect("equal"); a.axis("off")
a.set_title("(a) $p_c/p_g$ at 20 kPa, 9 positions")
ks = sorted(ratio); b.errorbar(ks, [np.mean(ratio[k]) for k in ks], yerr=[np.std(ratio[k], ddof=1) for k in ks],
                                marker="o", ms=3, capsize=2, color=C[0])
b.axhline(1, color="k", lw=0.5, ls=":"); b.set_xlabel("Bladder gauge pressure $p_g$ (kPa)"); b.set_ylabel("$p_c/p_g$ (mean ± SD)")
b.set_ylim(0.75, 1.25); b.set_title("(b) Mean ± SD of the 9 positions")
fig.tight_layout(); save(fig, "fig_field")

# ----------------------------------------------------------------------------- Fig: heterogeneity + calibration
fig, (a, b) = plt.subplots(2, 1, figsize=(W1, 3.9))
d = P("L2B5"); lv = sorted(d)
for k, i in enumerate(KEEP):
    g = np.array([d[t][2][i] for t in lv]); p = np.array([d[t][0] for t in lv])
    a.plot(p, g, color=C[[0, 2, 3, 4].index(i // 7) if i // 7 != 1 else 6], lw=0.6, alpha=0.8)
for r, lab in zip((0, 2, 3, 4), ("r0", "r2", "r3", "r4")):
    a.plot([], [], color=C[[0, 2, 3, 4].index(r)], label=lab)
a.legend(ncol=4, frameon=False, loc="upper left"); a.set_xlabel("Bladder gauge pressure $p_g$ (kPa)"); a.set_ylabel("Conductance $G$ (µS)")
a.set_title(f"(a) Raw response of 28 cells (CV {het[10.5]['cv_pct']:.0f}% at 10.5 kPa)")
for rows, col, lab in ((rows_0, C[6], "one pooled curve"), (rows_B, C[1], "per-cell, other install"), (rows_A, C[0], "per-cell, same install")):
    arr = np.array([(r[1], r[2], r[4]) for r in rows])
    xs = sorted(set(arr[:, 0])); med = [np.median(arr[arr[:, 0] == x, 2] - arr[arr[:, 0] == x, 1]) for x in xs]
    q1 = [np.percentile(arr[arr[:, 0] == x, 2] - arr[arr[:, 0] == x, 1], 25) for x in xs]
    q3 = [np.percentile(arr[arr[:, 0] == x, 2] - arr[arr[:, 0] == x, 1], 75) for x in xs]
    b.plot(xs, med, color=col, marker="o", ms=2.5, label=lab); b.fill_between(xs, q1, q3, color=col, alpha=0.15, lw=0)
b.axhline(0, color="k", lw=0.5); b.set_xlabel("Bladder gauge pressure $p_g$ (kPa)"); b.set_ylabel("$\\hat{p}_i - p_g$ (kPa)")
b.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, fontsize=5.8, handlelength=1.5,
         columnspacing=1.0, borderaxespad=0.2)
b.set_title("(b) Held-out error (median, IQR)", pad=16)
fig.tight_layout(); save(fig, "fig_calibration")

# ----------------------------------------------------------------------------- Fig: repeatability
fig, a = plt.subplots(figsize=(W1, 1.7))
lvs = sorted(rep); x = np.arange(len(lvs)); has_cd = "cross_day" in NUM; w = 0.27 if has_cd else 0.36
a.bar(x - (w if has_cd else w / 2), [rep[t]["pad_cv_G_within_pct"] for t in lvs], w, color=C[0], label="same installation (L2, n=4)")
a.bar(x + (0 if has_cd else w / 2), [rep[t]["pad_cv_G_across_pct"] for t in lvs], w, color=C[1], label="re-installation (L3, n=5)")
if has_cd:
    a.bar(x + w, [NUM["cross_day"][t]["cv_G_pct"] for t in lvs], w, color=C[2], label="next day, 12 h (L4, n=2)")
a.set_xticks(x); a.set_xticklabels([f"{t:g}" for t in lvs]); a.set_xlabel("Bladder pressure (kPa)")
a.set_ylabel("Per-cell CV of $G$ (%)"); a.legend(frameon=False)
fig.tight_layout(); save(fig, "fig_repeatability")

# ----------------------------------------------------------------------------- off-chamber stand holds
Z = np.array([(float(r[0]), float(r[1])) for r in list(csv.reader(open(R / "zta.csv")))[1:] if r[0][:1].isdigit()])


def curve(i, labs):
    return np.array(sorted([(G[i], pg) for l in labs for tg, (pg, _, G) in P(l).items() if np.isfinite(G[i])]))


def hold_series(i, t_reached, t_end, off, zero_t, labs):
    T, V = read_stream(zero_t - 12, t_end + 1)
    Fi = np.abs(np.interp(T, Z[:, 0], Z[:, 1]) - off)
    z = np.median(V[(T > zero_t - 10) & (T < zero_t) & (Fi < 0.05), i]) if ((T > zero_t - 10) & (T < zero_t) & (Fi < 0.05)).sum() > 30 else 309.0
    R = curve(i, labs); out = []
    for a0 in np.arange(0, t_end - t_reached - 5, 5):
        m = (T > t_reached + a0) & (T < t_reached + a0 + 5)
        if not m.any():
            continue
        F = np.median(Fi[m]); pa = (F + 0.19) / 490.9 * 1000
        g = mv2g(np.median(V[m, i]) - z, i); out.append((a0 + 2.5, float(np.interp(g, R[:, 0], R[:, 1]) / pa)))
    return out


holds = {}
t = ev_time("HOLD1 reached"); te = ev_time("HOLD1 180 s done"); tz = ev_time("HOLD1 start")
holds[("r2c2", 20.0)] = hold_series(16, t, te, 0.0, tz, ["L3I6w", "L3I6"])
for tt, l in EVENTS:
    if l.startswith("H2 reached"):
        w = l.split(); pd = w[2]; p = float(w[3][2:]); i = int(pd[1]) * 7 + int(pd[3])
        te = [t2 for t2, l2 in EVENTS if l2.startswith(f"H2 holdend {pd} p={w[3][2:]}")][0]
        prev = [t2 for t2, l2 in EVENTS if t2 < tt and (l2.startswith(f"H2 offset {pd}") or l2.startswith(f"H2 off {pd}"))][-1]
        holds[(pd, p)] = hold_series(i, tt, te, 0.0, prev + (50 if "off " in dict(EVENTS).get(prev, "") else 0), ["L3I6w", "L3I6"])
NUM["stand_hold_final_ratio"] = {f"{k[0]}@{k[1]:g}": float(np.mean([r for t_, r in v if t_ >= v[-1][0] - 20])) for k, v in holds.items()}
fig, (a, b) = plt.subplots(2, 1, figsize=(W1, 4.0), gridspec_kw={"height_ratios": [1.25, 1]})
for k, (key, s) in enumerate(sorted(holds.items())):
    s = np.array(s); col = C[["r2c2", "r2c4", "r3c2", "r3c4"].index(key[0])]
    a.plot(s[:, 0], s[:, 1], color=col, ls="-" if key[1] == 20 else "--", marker="o", ms=2,
           label=f"{key[0]} {key[1]:g} kPa")
a.axhline(1, color="k", lw=0.5, ls=":"); a.set_ylim(0, 1.15); a.set_xlabel("Time at constant force (s)")
a.set_ylabel("$\\hat{p}_i/p_\\mathrm{nom}$")
a.legend(frameon=False, ncol=4, fontsize=5.5, loc="upper center", bbox_to_anchor=(0.5, -0.22), columnspacing=0.8, handlelength=1.6)
a.set_title("(a) Off-chamber stand, gel indenter (d25)")
# (b) per-cell ratio after the hold (stand, pre-test curve L3I6) with the post-test curve (PW1) and the in-chamber
# dead weights on the same gel-faced d25 tray (W5/W5b, rounds 2-3, L3I6 curve) -- values from 00_stage_report.md sec. 4-6
CELLS = ["r2c2", "r2c4", "r3c2", "r3c4"]
PW1 = {("r2c2", 20): 0.85, ("r2c4", 10): 0.68, ("r2c4", 20): 0.92, ("r3c2", 10): 0.47, ("r3c2", 20): 0.99,
       ("r3c4", 10): 0.57, ("r3c4", 20): 0.82}
DW = {("r2c2", 10): 0.77, ("r2c2", 20): 0.81, ("r2c4", 10): 0.64, ("r2c4", 20): 0.71, ("r3c2", 10): 0.38,
      ("r3c2", 20): 0.67, ("r3c4", 10): 0.50, ("r3c4", 20): 0.61}
wb = 0.36
for j, (lv, col) in enumerate(((10, C[4]), (20, C[1]))):
    for k, cl in enumerate(CELLS):
        x = k + (j - 0.5) * wb; key = f"{cl}@{lv}"
        if key in NUM["stand_hold_final_ratio"]:
            v = NUM["stand_hold_final_ratio"][key]
            b.bar(x, v, wb * 0.92, color=col, label=f"stand, {lv} kPa" if k == 1 else None)
            b.text(x, 0.03, f"{v:.2f}", ha="center", fontsize=5, color="w", rotation=90, va="bottom")
        if (cl, lv) in PW1:
            b.plot(x, PW1[(cl, lv)], "_", ms=7, mew=1.2, color="k", label="stand, post-test curve" if (k, j) == (1, 1) else None)
        if (cl, lv) in DW:
            b.plot(x, DW[(cl, lv)], "x", ms=4, mew=0.9, color=C[0], label="dead weight in chamber" if (k, j) == (1, 1) else None)
b.axhline(1, color="k", lw=0.5, ls=":"); b.set_xticks(range(len(CELLS))); b.set_xticklabels(CELLS); b.set_ylim(0, 1.15)
b.set_ylabel("$\\hat{p}_i/p_\\mathrm{nom}$ after hold")
b.legend(frameon=False, ncol=2, fontsize=5.5, loc="upper center", bbox_to_anchor=(0.5, -0.14), columnspacing=0.8)
b.set_title("(b) Per-cell ratio, gel indenter (r2c2: 20 kPa only on the stand)")
fig.tight_layout(); save(fig, "fig_offchamber")
# single-panel version for the paper (v4: off-chamber test is a preliminary observation in the Discussion)
fig, a1 = plt.subplots(figsize=(W1, 2.3))
for key, s_ in sorted(holds.items()):
    s_ = np.array(s_); col = C[["r2c2", "r2c4", "r3c2", "r3c4"].index(key[0])]
    a1.plot(s_[:, 0], s_[:, 1], color=col, ls="-" if key[1] == 20 else "--", marker="o", ms=2, label=f"{key[0]} {key[1]:g} kPa")
a1.axhline(1, color="k", lw=0.5, ls=":"); a1.set_ylim(0, 1.15); a1.set_xlabel("Time at constant force (s)")
a1.set_ylabel("$\\hat{p}_i/p_\\mathrm{nom}$")
a1.legend(frameon=False, ncol=4, fontsize=5.5, loc="upper center", bbox_to_anchor=(0.5, -0.25), columnspacing=0.8, handlelength=1.6)
fig.tight_layout(); save(fig, "fig_offchamber_a")

# ----------------------------------------------------------------------------- hysteresis + creep
up, dn = plateaus("HYB", "up"), plateaus("HYB", "down")
fig, (a, b) = plt.subplots(2, 1, figsize=(W1, 3.4))
pu = sorted(up); pdn = sorted(dn)
a.plot([up[t][0] for t in pu], [np.nanmedian(up[t][2][KEEP]) for t in pu], "o-", ms=3, color=C[0], label="loading")
a.plot([dn[t][0] for t in pdn], [np.nanmedian(dn[t][2][KEEP]) for t in pdn], "s--", ms=3, color=C[1], label="unloading")
a.set_xlabel("Bladder gauge pressure $p_g$ (kPa)"); a.set_ylabel("Median $G$ (µS)"); a.legend(frameon=False); a.set_title("(a) Hysteresis (field median)")
gmax = np.nanmax(np.array([up[t][2] for t in pu]), 0)
NUM["hysteresis_pctFS"] = {f"{t:g}": float(np.nanmedian((dn[t][2] - up[t][2]) / gmax) * 100) for t in pdn if t in up}
cre = {}
# creep = median over the valid cells of each cell's own ratio G_i(t)/G_i(20 s). (V9 used the ratio of the field
# medians, which jumped at ~272 s when a different cell became the median, and its last plotted 5 s bin
# straddled the start of unloading.) Bins end at the hold end, the endpoint is the last 5 s of the 300 s hold.
for L, tz_label in (("CRB10", "HYB zero after sweep"), ("CRB20", "L2B6b zero after sweep")):
    ts, te = ev_time(f"{L} creep start"), ev_time(f"{L} creep end"); rs, re_ = ev_time(f"{L} recovery start"), ev_time(f"{L} recovery end")
    tz = ev_time(tz_label); _, Vz = read_stream(tz - 10, tz); V0 = np.median(Vz, 0)
    T, V = read_stream(ts, re_); G = mv2g(V - V0); G[V >= np.array([3150.] * 21 + [3100.] * 14)] = np.nan
    GK = G[:, KEEP]
    def win(a, b):
        m = (T >= a) & (T < b)
        return np.nanmedian(GK[m], 0) if m.any() else np.full(GK.shape[1], np.nan)
    g20 = win(ts + 17.5, ts + 22.5); g20[g20 < 5] = np.nan
    tb = np.arange(ts + 5, te - 2.4, 5); mm = [np.nanmedian(win(x - 2.5, min(x + 2.5, te)) / g20) for x in tb]
    tb = np.append(tb, te - 2.5); mm.append(np.nanmedian(win(te - 5, te) / g20))
    b.plot(tb - ts, mm, color=C[0] if L == "CRB10" else C[1], label=f"{L[3:]} kPa")
    gend = win(te - 5, te)
    cre[L] = {"hold_s": float(te - ts), "n_cells": int(np.sum(np.isfinite(gend / g20))),
              "creep_20s_to_300s_pct": float((np.nanmedian(gend / g20) - 1) * 100),
              "creep_20s_to_300s_pct_iqr": [float((np.nanpercentile(gend / g20, q) - 1) * 100) for q in (25, 75)],
              "creep_20s_to_60s_pct": float((np.nanmedian(win(ts + 57.5, ts + 62.5) / g20) - 1) * 100),
              "residual_after_300s_pct_of_hold": float(np.nanmedian(win(re_ - 5, re_ + 0.01)) / np.nanmedian(gend) * 100)}
b.set_xlabel("Time at constant pressure (s)"); b.set_ylabel("median $G_i/G_{i,20\\,s}$"); b.legend(frameon=False)
b.set_title("(b) Creep (median over cells of each cell's ratio)")
NUM["creep"] = cre
fig.tight_layout(); save(fig, "fig_hyst_creep")

# ----------------------------------------------------------------------------- Fig: calibration procedure (flow chart)
# six steps, each with a small inset drawn from the measured data (installation 6 = L3I8 for the time traces)
PR = np.loadtxt(R / "pressure.csv", delimiter=",", skiprows=1, usecols=(0, 1))
PR[:, 1] -= 0.384                                                       # gauge pressure after the MPX fix
def ptrace(t0, t1):
    m = (PR[:, 0] >= t0) & (PR[:, 0] <= t1)
    return PR[m, 0] - t0, PR[m, 1]
MU = {"line": "#46505a", "accent": "#9a6b5e", "sage": "#8a9b82", "ochre": "#c2a87c", "grey": "#b5b5b5",
      "light": "#e4e6e8", "frame": "#8c8c8c"}
fig = plt.figure(figsize=(W1, 4.1))
bg = fig.add_axes([0, 0, 1, 1]); bg.set_xlim(0, 1); bg.set_ylim(0, 1); bg.axis("off")
BW, BH, GX, GY = 0.475, 0.305, 0.05, 0.035
X0 = [0.0, BW + GX]; Y0 = [1 - BH, 1 - 2 * BH - GY, 1 - 3 * BH - 2 * GY]
SLOT = {1: (0, 0), 2: (1, 0), 3: (1, 1), 4: (0, 1), 5: (0, 2), 6: (1, 2)}          # snake order
STEPS = {1: ("Install and precondition", "8 cycles to 20 kPa (4.5 min)"),
         2: ("Ascending sweep", "17 levels, 2–20 kPa; all cells\nloaded together (6.1 min)"),
         3: ("Record each level", "15 s hold; median $G$ of\nthe last 10 s per cell"),
         4: ("Prepare signals", "readout model, leak correction;\nexclude shorted/clipped cells"),
         5: ("Fit each cell", "$\\hat{p}_i = a_i + b_i\\sqrt{G_i} + c_iG_i$\n(3–20 kPa, least squares)"),
         6: ("Validate and use", "evaluate on held-out sweeps\nand installations (6–20 kPa);\nin use, new $G_i$ → $\\hat{p}_i$\nwith the fitted curve")}
INS = {}
for k, (title, body) in STEPS.items():
    cx, cy = SLOT[k]; x, y = X0[cx], Y0[cy]
    bg.add_patch(Rectangle((x + 0.004, y + 0.004), BW - 0.008, BH - 0.008, fc="none", ec=MU["frame"], lw=0.5))
    bg.text(x + 0.02, y + BH - 0.036, f"({k}) {title}", ha="left", va="center", fontsize=6.2, weight="bold", color="k")
    bg.text(x + 0.02, y + BH - 0.066, body, ha="left", va="top", fontsize=5.1, linespacing=1.45)
    INS[k] = fig.add_axes([x + 0.09, y + 0.062, BW - 0.125, BH - 0.195])     # room for tick and axis labels
def arrow(p0, p1):
    bg.annotate("", xy=p1, xytext=p0, arrowprops=dict(arrowstyle="-|>", lw=0.8, color="#6e6e6e", shrinkA=0, shrinkB=0))
arrow((BW - 0.002, Y0[0] + BH / 2), (BW + GX + 0.002, Y0[0] + BH / 2))          # 1 -> 2
arrow((X0[1] + BW / 2, Y0[0] + 0.002), (X0[1] + BW / 2, Y0[1] + BH - 0.002))    # 2 -> 3
arrow((BW + GX + 0.002, Y0[1] + BH / 2), (BW - 0.002, Y0[1] + BH / 2))          # 3 -> 4
arrow((X0[0] + BW / 2, Y0[1] + 0.002), (X0[0] + BW / 2, Y0[2] + BH - 0.002))    # 4 -> 5
arrow((BW - 0.002, Y0[2] + BH / 2), (BW + GX + 0.002, Y0[2] + BH / 2))          # 5 -> 6
def mini(a, xl=None, yl=None):
    a.tick_params(labelsize=4.3, length=1.5, pad=1); [s_.set_linewidth(0.4) for s_ in a.spines.values()]
    a.spines["top"].set_visible(False); a.spines["right"].set_visible(False)
    if xl: a.set_xlabel(xl, fontsize=4.5, labelpad=0.5)
    if yl: a.set_ylabel(yl, fontsize=4.5, labelpad=0.5)
# 1: preload cycles, 2: ascending sweep (installation 6)
t0 = ev_time("L3I8 start"); t1 = ev_time("L3I8 preload 8 done"); tt, pp = ptrace(t0, t1)
INS[1].plot(tt / 60, pp, color=MU["line"], lw=0.6); mini(INS[1], "time (min)", "$p_g$ (kPa)"); INS[1].set_ylim(-1, 23)
t0 = ev_time("L3I8 zero before sweep"); t1 = ev_time("L3I8 zero after sweep"); tt, pp = ptrace(t0, t1)
INS[2].plot(tt / 60, pp, color=MU["line"], lw=0.6); mini(INS[2], "time (min)", "$p_g$ (kPa)"); INS[2].set_ylim(-1, 23)
# 3: one level, one cell: G over the 15-s hold, last 10 s shaded
EXC = 24                                   # example cell r3c3 (undamaged, clear step between levels)
t9 = ev_time("L3I8 hold up 9.0")
th, te = ev_time("L3I8 hold up 10.5"), ev_time("L3I8 end up 10.5"); tz = ev_time("L3I8 zero before sweep")
_, Vz = read_stream(tz - 10, tz); T3, V3 = read_stream(t9 + 5, te + 3)
g3 = mv2g(V3[:, EXC] - np.median(Vz[:, EXC]), EXC)
INS[3].plot(T3 - th, g3, color=MU["accent"], lw=0.6); INS[3].axvspan(te - th - 10, te - th, color=MU["light"], lw=0)
INS[3].axhline(np.median(g3[(T3 > te - 10) & (T3 <= te)]), color="k", lw=0.5, ls="--")
mini(INS[3], "time (s)", "$G$ (µS)")
yl = INS[3].get_ylim(); INS[3].set_ylim(yl[0], yl[1] + 0.12 * (yl[1] - yl[0]))
INS[3].text(te - th - 5, INS[3].get_ylim()[1], "last 10 s", fontsize=4.3, ha="center", va="top")
dy = 0.07 * (INS[3].get_ylim()[1] - INS[3].get_ylim()[0])
INS[3].text(t9 + 12 - th, np.median(g3[T3 < th - 6]) + dy, "9 kPa", fontsize=4.3, ha="center", va="bottom")
INS[3].text(-1.5, np.median(g3[(T3 > te - 10) & (T3 <= te)]) + 2 * dy, "10.5 kPa", fontsize=4.3, ha="center", va="bottom")
# 4: which cells are used (row 1 excluded; r0c5, r4c4 excluded above ~13 kPa)
a4 = INS[4]
for r in range(5):
    for c in range(7):
        col = MU["light"] if r == 1 else (MU["ochre"] if (r, c) in ((0, 5), (4, 4)) else MU["sage"])
        a4.add_patch(Rectangle((c, 4 - r), 0.85, 0.85, fc=col, ec="none"))
a4.set_xlim(-0.2, 11.2); a4.set_ylim(-0.2, 5); a4.set_aspect("equal"); a4.axis("off")
for yy, txt, col in ((4.4, "used", "#5f6f58"), (3.4, "row 1 excluded", "#8c8c8c"), (1.4, "excluded\nabove 13 kPa", "#8f7650")):
    a4.text(7.4, yy, txt, fontsize=4.3, color=col, va="center", linespacing=1.1)
# 5: plateau points and fitted curve of one cell (installation 1)
co1 = fit(INST1)[EXC]; gp = np.array(sorted([(G[EXC], pg) for l in INST1 for tg, (pg, _, G) in P(l).items()
                                             if 3.0 <= tg <= 20.0 and np.isfinite(G[EXC]) and G[EXC] > 0]))
gg = np.linspace(gp[:, 0].min(), gp[:, 0].max(), 100)
INS[5].plot(gp[:, 0], gp[:, 1], "o", ms=1.2, color=MU["line"]); INS[5].plot(gg, np.polyval(co1, np.sqrt(gg)), color=MU["accent"], lw=0.7)
mini(INS[5], "$G$ (µS)", "$p_g$ (kPa)")
# 6: text only (V10: the held-out error bars duplicated Table II)
INS[6].axis("off")
save(fig, "fig_procedure")

# ----------------------------------------------------------------------------- timing (plan 09)
def dur(a, b):
    return (ev_time(b) - ev_time(a)) / 60
NUM["timing"] = {
    "pneumatic_sweep_min": dur("L3I6 zero before sweep", "L3I6 zero after sweep"), "pneumatic_levels": 17, "pneumatic_cells": 35,
    "weights_W5b_min": (ev_time("W5b done") - ev_time("W5b start")) / 60, "weights_W5b_cell_levels": 3 * 2, "weights_W5b_placements": 18,
    "stand_H2_min": (ev_time("H2 done") - ev_time("H2 start")) / 60, "stand_H2_cell_levels": 3 * 2}
t_ = NUM["timing"]
t_["pneumatic_s_per_cell_level"] = t_["pneumatic_sweep_min"] * 60 / (t_["pneumatic_levels"] * t_["pneumatic_cells"])
# one reading of one cell at one level is the common unit (dead weights: 3 repeats per cell-level -> per placement)
t_["weights_s_per_placement"] = t_["weights_W5b_min"] * 60 / t_["weights_W5b_placements"]
t_["stand_s_per_placement"] = t_["stand_H2_min"] * 60 / t_["stand_H2_cell_levels"]      # one 2-min hold per cell-level
t_["precondition_min"] = {L: dur(f"{L} start", f"{L} preload 8 done") for L in ("L3I8", "L4p")}
t_["pneumatic_s_per_cell_level_incl_precondition"] = (t_["pneumatic_sweep_min"] + np.mean(list(t_["precondition_min"].values()))) \
    * 60 / (t_["pneumatic_levels"] * t_["pneumatic_cells"])
n_cl = len(KEEP) * t_["pneumatic_levels"]
t_["extrapolated_h_28cells_17levels"] = {"weights": n_cl * t_["weights_s_per_placement"] / 3600,
                                         "stand": n_cl * t_["stand_s_per_placement"] / 3600}
# valid cells per evaluation level (row 1 excluded; shorted / clipped cells drop out where G <= 0 or NaN)
NUM["valid_cells_per_level"] = {l: {f"{tg:g}": int(np.sum(np.isfinite(G[KEEP]) & (G[KEEP] > 0))) for tg, (_, _, G) in P(l).items()
                                    if tg in EVAL} for l in list(MAIN.values()) + ["L2B6b", "L3I8", "L4p"]}
json.dump(NUM, open(D / "results/numbers.json", "w"), indent=1, default=float)
print(json.dumps(NUM, indent=1, default=float)[:6000])
