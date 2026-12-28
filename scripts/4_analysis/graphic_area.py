#!/usr/bin/env python3
"""Section 6.5 and Table S5: graphic area, element counts and type height by year.

Sample: 3,000 notices per year (random.Random(31337): up to 350 per outlet-year, shuffled,
first 3,000); up to four candidates per notice, crops >= 24 px.

Per year:
  pct_with_graphic        classifier-confirmed (a candidate not classified as display type)
  mean_n_elements         confirmed elements per notice
  mean_area_pct           confirmed element area as % of notice area
  pct_geometric           stage-1 candidates only (before the classifier)
  median_type_height_pct  median glyph height as % of notice height

    python3 graphic_area.py OUT_CSV
"""
import csv, os, random, sys, time
from concurrent.futures import ProcessPoolExecutor
import multiprocessing
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "3_images"))
import propose
from propose import analyse, crop_of, load_rgb
from vision_lib import embed, load_probe, MAXC, MIN_PX

P = "."
PER_YEAR = 3000


def stage1(path):
    try:
        img = load_rgb(path)
        a = analyse(path, img=img)
    except Exception:
        return path, None
    W, H = a["size"]
    cands = [g for g in a["regions"] if not g["is_text"]][:MAXC]
    out = []
    for g in cands:
        c = crop_of(path, g, img=img)
        if c.width < MIN_PX or c.height < MIN_PX:
            continue
        c.thumbnail((256, 256), Image.LANCZOS)
        out.append((c, g["rel_area"]))
    return path, {"geo": len(cands) > 0, "crops": out, "type_h": a["median_h"] / H if H else np.nan}


def main(out_csv):
    probe = load_probe(os.path.join(HERE, "..", "..", "model", "probe.pkl"))
    rnd = random.Random(31337)
    pubs = sorted(os.listdir(f"{P}/data/images"))
    rows = []
    ctx = multiprocessing.get_context("fork")
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=16, mp_context=ctx) as ex:
        for yr in range(2010, 2026):
            cand = []
            for pub in pubs:
                d = f"{P}/data/images/{pub}/{yr}"
                if not os.path.isdir(d):
                    continue
                names = [n for n in os.listdir(d) if n.lower().endswith((".jpg", ".jpeg"))]
                if names:
                    cand += [os.path.join(d, n) for n in rnd.sample(names, min(len(names), PER_YEAR // 10 + 50))]
            rnd.shuffle(cand)
            res = [r for r in ex.map(stage1, cand[:PER_YEAR], chunksize=16) if r[1] is not None]
            crops = [c for _, r in res for c, _ in r["crops"]]
            cls = probe["multi"].predict(embed(crops)) if crops else []
            k = 0; n_el = []; area = []; graphic = []
            for _, r in res:
                e = a = 0
                for _c, ra in r["crops"]:
                    if cls[k] != "T":
                        e += 1; a += ra
                    k += 1
                n_el.append(e); area.append(a); graphic.append(e > 0)
            n = len(res)
            rows.append({"year": yr, "n": n,
                         "pct_with_graphic": round(100 * np.mean(graphic), 2),
                         "mean_n_elements": round(float(np.mean(n_el)), 3),
                         "mean_area_pct": round(100 * float(np.mean(area)), 3),
                         "pct_geometric": round(100 * np.mean([r["geo"] for _, r in res]), 2),
                         "median_type_height_pct": round(100 * float(np.nanmedian([r["type_h"] for _, r in res])), 3)})
            print(rows[-1], f"{time.time()-t0:.0f}s", flush=True)
    with open(out_csv, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    main(sys.argv[1])
