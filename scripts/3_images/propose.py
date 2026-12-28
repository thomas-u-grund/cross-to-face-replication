#!/usr/bin/env python3
"""Stage 1: geometric proposal of graphic regions in a death notice.

    analyse(path) -> {"size": (w, h), "regions": [region, ...], "median_h": float}
    region = {"box": (x0, y0, x1, y1) in image pixels, "is_text": bool,
              "rel_area": box area / notice area, "why": str}

Steps
  1. grey scale on white (transparent backgrounds become white), downscale so that the
     longer side is at most WORK_PX;
  2. Otsu binarisation (ink = darker than the threshold);
  3. frame removal: components enclosing the notice (spanning more than 85% of both width
     and height with fill under 15%), lines in the 2% border band and thin horizontal
     rules are erased;
  4. connected components (8-neighbourhood); the median glyph height is the median
     height of small, letter-sized components;
  5. a component is a graphic candidate if it is taller than 2.4 x the median glyph
     height, or wider than 8 x and taller than 1.6 x, or has more than 60 x the median
     glyph's ink;
  6. display type: a candidate with at least MIN_NEIGHBOURS components of similar height
     (0.55-1.8 x) within 1.2 candidate heights that share its baseline or top line
     (tolerance 12% of its height) is marked as text (is_text=True);
  7. candidate boxes within one median glyph height of each other are merged.
At most 8 regions are returned, non-text first, then by area, largest first.
"""
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from skimage.filters import threshold_otsu

WORK_PX = 1000          # longer side used for the geometry
HEIGHT_FACTOR = 2.4     # candidate: taller than 2.4 x median glyph height (paper)
WIDE_FACTOR = 8.0       # "unusually wide": wider than 8 x median glyph height ...
WIDE_TALL = 1.6         # ... and taller than 1.6 x median glyph height
AREA_FACTOR = 60.0      # "unusually large": more ink pixels than 60 x the median glyph
BASE_TOL = 0.12         # baseline alignment tolerance, as a share of the candidate height
SIM_LO, SIM_HI = 0.55, 1.8   # "similar height" for the display-type test
GAP_FACTOR = 1.2        # "short horizontal gap", in units of the candidate height
MERGE_GAP = 1.0         # boxes closer than this many median glyph heights are merged
MAX_REGIONS = 8
STRICT_FRAME = True     # only enclosing frames and border lines count as frame
MIN_NEIGHBOURS = 2     # aligned neighbours needed to call a candidate display type


def _grey_on_white(img):
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        img = img.convert("RGBA")
        bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
        bg.alpha_composite(img)
        img = bg
    return img.convert("L")


def load_rgb(path):
    img = Image.open(path)
    img.load()
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        img = img.convert("RGBA")
        bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
        bg.alpha_composite(img)
        img = bg
    return img.convert("RGB")


def _merge(boxes, gap):
    """Merge boxes (x0, y0, x1, y1) that overlap or lie within `gap` of each other."""
    boxes = [list(b) for b in boxes]
    changed = True
    while changed and len(boxes) > 1:
        changed = False
        out = []
        while boxes:
            a = boxes.pop()
            i = 0
            while i < len(boxes):
                b = boxes[i]
                if (a[0] - gap <= b[2] and b[0] - gap <= a[2] and
                        a[1] - gap <= b[3] and b[1] - gap <= a[3]):
                    a = [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]
                    boxes.pop(i)
                    changed = True
                else:
                    i += 1
            out.append(a)
        boxes = out
    return [tuple(b) for b in boxes]


def analyse(path, img=None):
    if img is None:
        img = Image.open(path)
        img.load()
    W, H = img.size
    g = _grey_on_white(img)
    s = min(1.0, WORK_PX / max(W, H))
    if s < 1.0:
        g = g.resize((max(1, round(W * s)), max(1, round(H * s))), Image.BILINEAR)
    a = np.asarray(g, dtype=np.uint8)
    h, w = a.shape
    if a.max() - a.min() < 20:
        return {"size": (W, H), "regions": [], "median_h": 0.0}
    t = threshold_otsu(a)
    ink = a < t

    # frame removal: components that touch a 2% border band and are thin and long,
    # or span > 85% of width/height with fill below 15% (frames, rules)
    lab, n = ndi.label(ink, structure=np.ones((3, 3), bool))
    if n == 0:
        return {"size": (W, H), "regions": [], "median_h": 0.0}
    objs = ndi.find_objects(lab)
    cnt = np.bincount(lab.ravel(), minlength=n + 1)
    band = max(2, int(0.02 * min(h, w)))
    drop = np.zeros(n + 1, bool)
    for i, sl in enumerate(objs, 1):
        y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
        bh, bw = y1 - y0, x1 - x0
        fill = cnt[i] / float(bh * bw)
        touches = x0 < band or y0 < band or x1 > w - band or y1 > h - band
        if STRICT_FRAME:
            # a frame encloses the notice: wide AND tall, or a long line lying in the border band
            spans = bw > 0.85 * w and bh > 0.85 * h
            edge_line = touches and ((bw > 0.5 * w and bh < 0.05 * h) or (bh > 0.5 * h and bw < 0.05 * w)
                                     and (x0 < band or x1 > w - band))
            frame = (spans and fill < 0.15) or edge_line
        else:
            spans = bw > 0.85 * w or bh > 0.85 * h
            frame = (spans and fill < 0.15) or (touches and (bw > 0.5 * w or bh > 0.5 * h) and fill < 0.3)
        if frame:
            drop[i] = True
        elif bh <= 3 and bw > 0.3 * w:      # horizontal rules
            drop[i] = True
    if drop.any():
        ink[drop[lab]] = False
        lab, n = ndi.label(ink, structure=np.ones((3, 3), bool))
        if n == 0:
            return {"size": (W, H), "regions": [], "median_h": 0.0}
        objs = ndi.find_objects(lab)
        cnt = np.bincount(lab.ravel(), minlength=n + 1)

    boxes = np.array([(sl[1].start, sl[0].start, sl[1].stop, sl[0].stop) for sl in objs], float)
    bw = boxes[:, 2] - boxes[:, 0]
    bh = boxes[:, 3] - boxes[:, 1]
    area = cnt[1:].astype(float)
    # letter-sized components: not specks, not huge, not extreme aspect ratios
    glyph = (area >= 6) & (bh >= 4) & (bh < 0.1 * h) & (bw < 6 * bh)
    if glyph.sum() < 10:
        med_h = float(np.median(bh[area >= 6])) if (area >= 6).any() else 10.0
        med_a = float(np.median(area[area >= 6])) if (area >= 6).any() else 30.0
    else:
        med_h = float(np.median(bh[glyph]))
        med_a = float(np.median(area[glyph]))
    med_h = max(med_h, 3.0)

    cand = (bh > HEIGHT_FACTOR * med_h) | ((bw > WIDE_FACTOR * med_h) & (bh > WIDE_TALL * med_h)) \
        | (area > AREA_FACTOR * med_a)
    cand &= area >= 12
    idx = np.flatnonzero(cand)

    # display type: a baseline-aligned neighbour of similar height nearby (any component,
    # so that a large initial next to smaller letters of the same line also counts)
    sig = np.flatnonzero((area >= 6) & (bh >= 0.8 * med_h))
    sb, st, sh, sx0, sx1 = boxes[sig, 3], boxes[sig, 1], bh[sig], boxes[sig, 0], boxes[sig, 2]
    is_text = {}
    for i in idx:
        x0, y0, x1, y1 = boxes[i]
        hh = bh[i]
        # aligned on the baseline, or on the top line (letters with descenders: p, y, g)
        aligned = (np.abs(sb - y1) <= BASE_TOL * hh + 1) | (np.abs(st - y0) <= BASE_TOL * hh + 1)
        ok = aligned & (sh >= SIM_LO * hh) & (sh <= SIM_HI * hh)
        gap = np.maximum(sx0 - x1, x0 - sx1)
        ok &= (gap <= GAP_FACTOR * hh) & (sig != i)
        is_text[i] = int(ok.sum()) >= MIN_NEIGHBOURS

    gap = MERGE_GAP * med_h
    graph = _merge([tuple(boxes[i]) for i in idx if not is_text[i]], gap)
    texty = _merge([tuple(boxes[i]) for i in idx if is_text[i]], gap)
    # a text box lying inside a graphic box belongs to the graphic
    texty = [b for b in texty if not any(b[0] >= G[0] - gap and b[1] >= G[1] - gap and
                                         b[2] <= G[2] + gap and b[3] <= G[3] + gap for G in graph)]

    inv = 1.0 / s
    regions = []
    for boxes_, flag in ((graph, False), (texty, True)):
        for (x0, y0, x1, y1) in sorted(boxes_, key=lambda b: -(b[2] - b[0]) * (b[3] - b[1])):
            X0, Y0 = max(0, int(x0 * inv)), max(0, int(y0 * inv))
            X1, Y1 = min(W, int(np.ceil(x1 * inv))), min(H, int(np.ceil(y1 * inv)))
            regions.append({"box": (X0, Y0, X1, Y1), "is_text": flag,
                            "rel_area": (X1 - X0) * (Y1 - Y0) / float(W * H),
                            "why": "display type" if flag else "graphic"})
    return {"size": (W, H), "regions": regions[:MAX_REGIONS], "median_h": med_h * inv}


def crop_of(path, region, img=None, pad=0.04):
    """The region cut from the notice in colour, with a small margin, on white."""
    if img is None:
        img = load_rgb(path)
    W, H = img.size
    x0, y0, x1, y1 = region["box"]
    px, py = int(pad * (x1 - x0)) + 2, int(pad * (y1 - y0)) + 2
    return img.crop((max(0, x0 - px), max(0, y0 - py), min(W, x1 + px), min(H, y1 + py)))
