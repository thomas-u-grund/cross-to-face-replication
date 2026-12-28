#!/usr/bin/env python3
"""Figure 1: representative graphic elements, from the coded validation crops.

Each tile is one of the 540 validation crops (data/validation/crops/NNNN.png), trimmed to
its ink and scaled into a cell. TILES lists the crop index and label of every tile.
Writes results/figures/fig1.png.
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

TILES = {
    "Religious": [
        (398, "Latin cross"), (43, "cross, shadowed"), (365, "cross with wheat"),
        (244, "cross with rose"), (404, "cross, rose vine"), (230, "alpha and omega"),
        (31, "praying hands"), (12, "angel"),
    ],
    "Secular and personal": [
        (78, "rose"), (92, "tree"), (310, "dove"), (91, "sunrise"),
        (238, "anchor"), (480, "stars"), (23, "miners' hammers"), (33, "treble clef"),
    ],
}
CROPS = "data/validation/crops"
OUT = "results/figures/fig1.png"


def trim(im, thr=200):
    a = np.asarray(im.convert("L"))
    ys, xs = np.where(a < thr)
    return im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)) if len(xs) else im


def main():
    rows = list(TILES)
    ncol = max(len(v) for v in TILES.values())
    fig, axes = plt.subplots(len(rows), ncol, figsize=(1.37 * ncol + 0.5, 3.7),
                             gridspec_kw={"hspace": 0.45, "wspace": 0.25})
    fig.subplots_adjust(left=0.06, right=0.99)
    for r, row in enumerate(rows):
        for c in range(ncol):
            ax = axes[r, c]
            ax.set_axis_off()
            if c >= len(TILES[row]):
                continue
            idx, label = TILES[row][c]
            ax.set_title(label, fontsize=7.5, color="#222222")
            im = trim(Image.open(os.path.join(CROPS, f"{idx:04d}.png")).convert("RGB"))
            ax.imshow(im)
            ax.set_xlim(-0.08 * im.width, 1.08 * im.width)
            ax.set_ylim(1.08 * im.height, -0.08 * im.height)
            ax.set_aspect("equal", adjustable="datalim")
        fig.text(0.015, 0.73 - 0.47 * r, row, rotation=90, ha="left", va="center",
                 fontsize=10.5, fontweight="bold", color="#2C4A6E")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    fig.savefig(OUT, dpi=200, facecolor="white", bbox_inches="tight")


if __name__ == "__main__":
    main()
