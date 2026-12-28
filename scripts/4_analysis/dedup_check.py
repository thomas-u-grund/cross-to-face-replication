#!/usr/bin/env python3
"""Section 3.2: the main image results on the deduplicated corpus.

Deduplicated corpus: the canonical member of every text-duplicate cluster in
data/dedup/members.csv (is_canonical == 1); 4,892,510 notices without the two excluded
portals. A notice is identified by outlet, year and image file name, because file names
repeat across outlets. For the full and the deduplicated corpus: Christian symbol
(p_relig >= 0.5), portrait (n_F > 0) and any graphic (has_graphic) in 2010 and 2025, and the
Table 4 within-outlet model (binomial GLM on outlet-year cells with n >= 100, linear year,
outlet fixed effects, SEs clustered by outlet).

    python3 dedup_check.py VISION_DIR MEMBERS_CSV
"""
import glob, os, sys
import numpy as np, pandas as pd, statsmodels.api as sm

EXCL = {"rz_trauer_de", "www_trauer_lueneburg_de"}
VIS, MEM = sys.argv[1], sys.argv[2]
# Image file names repeat across outlets (the same notice sold to several portals), so a
# notice is identified by outlet, year and file name.
mem = pd.read_csv(MEM, usecols=["cluster_id", "publisher", "year", "image_filename", "is_canonical"])
canon = set(zip(*[mem.loc[mem.is_canonical == 1, c] for c in ("publisher", "year", "image_filename")]))
mx = mem[~mem.publisher.isin(EXCL)]
cpub = mx[mx.is_canonical == 1].set_index("cluster_id").publisher
dups = mx[mx.is_canonical == 0]
print(f"text duplicates: {len(mx):,} records, {len(dups):,} removed ({100 * len(dups) / len(mx):.1f}%), "
      f"{100 * (dups.cluster_id.map(cpub) == dups.publisher).mean():.1f}% of them in the same outlet as the kept record")
del mem, mx, dups, cpub
rows = []
for f in sorted(glob.glob(os.path.join(VIS, "*", "vision_*.csv"))):
    pub = os.path.basename(os.path.dirname(f))
    if pub in EXCL:
        continue
    v = pd.read_csv(f, usecols=["year", "image_filename", "p_relig", "has_graphic", "n_F"])
    v["relig"] = (pd.to_numeric(v.p_relig, errors="coerce").fillna(0) >= 0.5).astype(int)
    v["portrait"] = (v.n_F > 0).astype(int)
    v["graphic"] = v.has_graphic.fillna(0).astype(int)
    v["dedup"] = np.array([(pub, y, fn) in canon for y, fn in zip(v.year, v.image_filename)], dtype=bool)
    for flag, sub in (("full", v), ("dedup", v[v.dedup])):
        g = sub.groupby("year")[["relig", "portrait", "graphic"]].agg(["sum", "count"])
        for yr, r in g.iterrows():
            rows.append(dict(corpus=flag, publisher=pub, year=yr, n=int(r[("relig", "count")]),
                             relig=int(r[("relig", "sum")]), portrait=int(r[("portrait", "sum")]),
                             graphic=int(r[("graphic", "sum")])))
d = pd.DataFrame(rows)


def model(c, out):
    use = c[c.n >= 100]
    X = pd.concat([pd.DataFrame({"t": use.year - 2010}),
                   pd.get_dummies(use.publisher, prefix="p", drop_first=True, dtype=float)], axis=1)
    X = sm.add_constant(X, has_constant="add").astype(float)
    y = np.column_stack([use[out], use.n - use[out]])
    m = sm.GLM(y, X, family=sm.families.Binomial()).fit(
        cov_type="cluster", cov_kwds={"groups": use.publisher.astype("category").cat.codes})
    b, se = m.params["t"], m.bse["t"]
    return np.exp(b), np.exp(b - 1.96 * se), np.exp(b + 1.96 * se)


for flag in ("full", "dedup"):
    c = d[d.corpus == flag]
    print(f"\n[{flag}] notices {c.n.sum():,}")
    for out in ("relig", "portrait", "graphic"):
        a, z = c[c.year == 2010], c[c.year == 2025]
        o, lo, hi = model(c, out)
        print(f"  {out:<9} 2010 {100*a[out].sum()/a.n.sum():5.1f}%  2025 {100*z[out].sum()/z.n.sum():5.1f}%"
              f"   OR/yr {o:.4f} ({lo:.4f}-{hi:.4f})  x15 {o**15:.2f}")
