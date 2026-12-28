#!/usr/bin/env python3
"""Composition of the notice over time, styled to match the signing-group figure.

Three components share the palette used in Figure 5 so a reader can carry the
colours between them. Total graphic presence is the reference against which the
components move, so it is drawn dark and dashed rather than as a fourth peer.
"""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

P = "."
EXCLUDED = {"www_trauer_lueneburg_de", "rz_trauer_de"}   # collection failed (paper §3.1)

plt.rcParams.update({"font.family": "serif",
                     "font.serif": ["Times New Roman", "Liberation Serif", "DejaVu Serif"],
                     "axes.edgecolor": "#B8B8B4", "axes.linewidth": 0.7})

vis = (pd.read_csv(f"{P}/work/analysis/publisher_year_panel.csv")
         .query("publisher not in @EXCLUDED")
         .groupby("year")[["n", "relig", "graphic", "portrait"]].sum())
txt = (pd.read_csv(f"{P}/work/analysis/publisher_year_panel.csv")
         .query("publisher not in @EXCLUDED")
         .groupby("year")[["txt_n", "second"]].sum())

series = [
    ("any graphic",            100 * vis.graphic / vis.n,  "#33363B", (4, 2.4),  0),
    ("Christian symbol",       100 * vis.relig / vis.n,    "#35609E", None,     -8),
    ("second-person forms",   100 * txt.second / txt.txt_n, "#1E8A6E", None,    0),
    # the two lines converge on almost the same endpoint, so their labels are
    # nudged apart vertically rather than left to collide
    ("portrait photograph",    100 * vis.portrait / vis.n, "#CE7020", None,      8),
]

fig, ax = plt.subplots(figsize=(7.2, 4.3))
for lab, y, colour, dash, dy in series:
    ax.plot(y.index, y, color=colour, lw=2, solid_capstyle="round",
            dashes=dash if dash else (None, None))
    ax.plot(y.index[-1], y.iloc[-1], "o", color=colour, ms=4.5,
            mec="white", mew=1.2, zorder=3)
    ax.annotate(f"{lab}  {y.iloc[-1]:.1f}%", xy=(y.index[-1], y.iloc[-1]),
                xytext=(8, dy), textcoords="offset points", va="center",
                fontsize=8.6, color=colour, fontweight="medium",
                annotation_clip=False)

ax.set_xlim(2009.5, 2025.4); ax.set_ylim(0, 72)
ax.set_xticks([2010, 2013, 2016, 2019, 2022, 2025])
ax.set_ylabel("% of notices", fontsize=9.5)
ax.tick_params(labelsize=8.5, length=2.5, color="#B8B8B4")
ax.grid(axis="y", color="#E6E6E2", lw=0.7); ax.set_axisbelow(True)
for s in ("top", "right"): ax.spines[s].set_visible(False)

# the caption carries the title and the note, so the panel keeps the space
fig.subplots_adjust(left=.085, right=.70, top=.97, bottom=.11)
out = f"{P}/results/figures/fig2_composition.png"
fig.savefig(out, dpi=200, facecolor="white")
print("wrote", out)
for lab, y, _, _, _ in series:
    print(f"  {lab:<28}{y.iloc[0]:>6.1f}% -> {y.iloc[-1]:>5.1f}%")
