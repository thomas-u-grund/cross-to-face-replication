#!/usr/bin/env python3
"""Run stage 1 on a list of notices and return, per notice, the region counts and the
candidate crops (as 256-px thumbnails). Used by the training and evaluation scripts."""
import os, sys
from concurrent.futures import ProcessPoolExecutor
import multiprocessing
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from propose import analyse, crop_of, load_rgb
from vision_lib import MAXC, MIN_PX
import propose
FILL = os.environ.get("FILL", "0") == "1"
propose.MIN_NEIGHBOURS = int(os.environ.get("MIN_NB", "2"))
propose.STRICT_FRAME = os.environ.get("STRICT", "1") == "1"


def one(path):
    """-> (path, n_regions, n_cand, [crops]) ; crops of the first MAXC candidates >= MIN_PX."""
    try:
        img = load_rgb(path)
        a = analyse(path, img=img)
    except Exception:
        return path, -1, 0, []
    cands = [g for g in a["regions"] if not g["is_text"]]
    if FILL:   # pass display-type regions to the classifier too, after the graphic candidates
        cands += [g for g in a["regions"] if g["is_text"]]
    cands = cands[:MAXC]
    crops = []
    for g in cands:
        c = crop_of(path, g, img=img)
        if c.width < MIN_PX or c.height < MIN_PX:
            continue
        c.thumbnail((256, 256), Image.LANCZOS)
        crops.append(c)
    return path, len(a["regions"]), len(cands), crops


def run(paths, workers=16, chunksize=8):
    ctx = multiprocessing.get_context("fork")
    with ProcessPoolExecutor(max_workers=workers, mp_context=ctx) as ex:
        for r in ex.map(one, paths, chunksize=chunksize):
            yield r
