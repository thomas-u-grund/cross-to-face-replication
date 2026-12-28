#!/usr/bin/env python3
"""Commemorative change by who wrote the notice.

Small multiples rather than five overlapping lines: five categorical hues
cannot be separated reliably under colour-vision deficiency, so the relation
goes on the facet and only three colours are needed inside each panel.
"""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

P = "."
EXCLUDED = {"www_trauer_lueneburg_de", "rz_trauer_de"}   # collection failed (paper §3.1)
ORDER = ["spouse_only", "sibling_only", "spouse_desc", "desc_only", "grandchild_only", "parent"]
LABEL = {"spouse_only": "Spouse\nalone", "sibling_only": "Siblings\nalone",
         "spouse_desc": "Spouse with\ndescendants", "desc_only": "Descendants\nalone",
         "grandchild_only": "Grandchildren\nalone", "parent": "Parents\n(child died)"}
# same palette and treatment as Figure 3: total graphic presence is the
# reference the components move against, so it is dark and dashed, not a peer
SERIES = [("graphic", "any graphic", "#33363B", (4, 2.4)),
          ("relig", "Christian symbol", "#35609E", None),
          ("second", "second-person forms", "#1E8A6E", None),
          ("portrait", "portrait photograph", "#CE7020", None)]

plt.rcParams.update({"font.family": "serif",
                     "font.serif": ["Times New Roman", "Liberation Serif", "DejaVu Serif"],
                     "axes.edgecolor": "#B8B8B4", "axes.linewidth": 0.7})

d = pd.read_csv(f"{P}/work/analysis/relation_cells.csv")
d = d[~d.publisher.isin(EXCLUDED)]
d = d[d.relation.isin(ORDER)]
g = d.groupby(["relation", "year"]).sum(numeric_only=True).reset_index()

fig, axes = plt.subplots(2, 3, figsize=(7.2, 5.9), sharey=True, sharex=True)
axes = axes.ravel()
for ax, rel in zip(axes, ORDER):
    sub = g[g.relation == rel].sort_values("year")
    n = int(sub.n.sum())
    for col, lab, colour, dash in SERIES:
        y = 100 * sub[col] / sub.n
        ax.plot(sub.year, y, color=colour, lw=1.8, solid_capstyle="round",
                dashes=dash if dash else (None, None))
        ax.plot(sub.year.iloc[-1], y.iloc[-1], "o", color=colour, ms=4,
                mec="white", mew=1.1, zorder=3)
    ax.set_title(f"{LABEL[rel].replace(chr(10), ' ')}\n{n:,} notices", fontsize=9, pad=5)
    ax.set_xlim(2009.4, 2025.6); ax.set_ylim(0, 82)
    ax.set_xticks([2010, 2015, 2020, 2025])
    ax.tick_params(labelsize=8, length=2.5, color="#B8B8B4")
    ax.grid(axis="y", color="#E6E6E2", lw=0.7)
    ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
for k in (0, 3): axes[k].set_ylabel("% of notices", fontsize=9)

# label the series once, on the widest panel, instead of a detached legend box
# a legend row under the title keeps the panels free of overlapping text
from matplotlib.lines import Line2D
fig.legend([Line2D([], [], color=c, lw=1.8, dashes=d if d else (None, None))
            for _, _, c, d in SERIES],
           [lab for _, lab, _, _ in SERIES], loc="upper left",
           bbox_to_anchor=(0.085, 0.995), ncol=4, frameon=False,
           fontsize=10, handlelength=2.0, columnspacing=1.8, handletextpad=0.6)

# the caption carries the title and the note, so the panel keeps the space
fig.subplots_adjust(left=.095, right=.985, top=.90, bottom=.075, wspace=.13, hspace=.34)
out = f"{P}/results/figures/fig4_producers.png"
fig.savefig(out, dpi=200, facecolor="white")
print("wrote", out)
