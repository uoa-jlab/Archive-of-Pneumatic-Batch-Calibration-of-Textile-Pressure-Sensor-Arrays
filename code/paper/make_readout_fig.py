#!/usr/bin/env python3
"""Simplified readout circuit (one read line of the v1.5.F board) -> results/figures/fig_readout.{pdf,png}.

  python make_readout_fig.py        (needs schemdraw >= 0.19)
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import schemdraw
import schemdraw.elements as elm

FIG = Path(__file__).resolve().parents[2] / "results/figures"
matplotlib.rcParams.update({"mathtext.fontset": "stix", "font.family": "serif", "font.serif": ["Times New Roman"]})
schemdraw.config(font="Times New Roman", fontsize=19, lw=1.8)
schemdraw.use("matplotlib")

with schemdraw.Drawing(show=False) as d:
    d.config(unit=2.2)
    op = elm.Opamp(leads=True).anchor("in1")
    # read line r: from the inverting input to the left; one cell per select line hangs from it
    elm.Line().left().at(op.in1).length(1.6)
    n_sel = d.here
    elm.Line().left().length(4.2)
    n_off = d.here
    elm.Label().at((n_off[0] + 2.1, n_off[1] + 0.35)).label("read line $r$")
    # selected line j: pulled to 0 V by its open-drain GPIO
    elm.Dot().at(n_sel)
    elm.Resistor().down().at(n_sel).label("$G_{rj}$", loc="top")
    elm.Line().down().length(0.6)
    elm.Ground()
    elm.Label().at((n_sel[0] - 0.4, n_sel[1] - 2.75)).label("select $j$\n0 V", halign="right")
    # an unselected line floats; on column 6 the 10-kΩ pull-down R11 still drains current (the leak)
    elm.Dot().at(n_off)
    elm.Resistor().down().at(n_off).label("$G_{r6}$", loc="top")
    c6 = d.here
    elm.Dot()
    elm.Label().at((c6[0] + 0.15, c6[1] + 0.05)).label("col. 6, open", halign="left", valign="bottom")
    elm.Resistor().down().at(c6).label("$R_{11}$ = 10 kΩ", loc="top").linestyle("--")
    elm.Ground()
    # feedback resistor
    elm.Dot().at(op.in1)
    elm.Line().up().at(op.in1).length(1.0)
    elm.Resistor().right().tox(op.out).label("$R_{\\mathrm{fb}}$ = 8.2 kΩ")
    elm.Line().down().toy(op.out)
    elm.Dot()
    elm.Line().right().at(op.out).length(0.6)
    elm.Tag().right().label("ADC", fontsize=19)
    # reference at the non-inverting input: 3.3 V divided by 1.8 kΩ / 200 Ω, buffered
    elm.Line().down().at(op.in2).length(0.5)
    elm.SourceV().down().reverse().label("$V_{\\mathrm{ref}}$ = 0.33 V", loc="bottom")
    elm.Ground()
    d.save(str(FIG / "fig_readout.png"), dpi=300)
    d.save(str(FIG / "fig_readout.pdf"))
print("ok")
