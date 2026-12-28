#!/usr/bin/env python3
"""Table 2: notice-level validation of the Christian-symbol and portrait measures.

Runs the full pipeline (stage 1, CLIP, probe) on the 300 validation notices and compares
the result with the coder's notice-level codes.

- Each notice is weighted by the population of its sampling stratum (period x religious x
  portrait) divided by the number of coded notices in that stratum.
- The intervals come from 4,000 stratified bootstrap resamples.

Inputs, read from the project root:
    data/validation/notice_sample.csv   idx, publisher, year, image_filename, period,
                                        pred_relig, pred_portrait (sampling strata)
    data/validation/notice_codes.tsv    idx, relig, portrait (coder's codes; unclear = NA)
    work/training/strata_notices.csv    period, rel, por, population (from sample.py)
    data/images/<outlet>/<year>/<image_filename>
Writes work/training/validation_notices.csv and prints Table 2.

Also compares the pipeline with the reference classification on the 6,000 test notices of
sample.py (work/training/test_notices.csv, 2,000 per period): agreement and Cohen's kappa
for the Christian symbol, the portrait and any graphic, by period.
"""
import os, sys, time
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vision_lib import embed, load_probe, notice_record
from stage1_crops import run

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.join("work", "training")
STRATA = ["period", "pred_relig", "pred_portrait"]


def pipeline(df, probe):
    paths = [f"data/images/{r.publisher}/{r.year}/{r.image_filename}" for r in df.itertuples()]
    res, batch = {}, []

    def flush():
        crops = [c for _, _, _, cs in batch for c in cs]
        X = embed(crops) if crops else np.zeros((0, 512), np.float32)
        k = 0
        for path, nreg, ncand, cs in batch:
            f = X[k:k + len(cs)]; k += len(cs)
            res[path] = notice_record(max(nreg, 0), ncand, f, probe)
        batch.clear()
    t0 = time.time()
    for i, r in enumerate(run(paths)):
        batch.append(r)
        if len(batch) >= 500:
            flush()
            print(f"  {i+1:,}/{len(paths):,} {time.time()-t0:.0f}s", flush=True)
    flush()
    return pd.DataFrame([res[p] for p in paths], index=df.index)


def rates(x, pop, pc, tc):
    ns = x.groupby(STRATA).size().to_dict()
    w = np.array([pop[k] / ns[k] for k in zip(x.period, x.pred_relig, x.pred_portrait)])
    p, t = x[pc].values, x[tc].values.astype(int)
    tp = (w * (p == 1) * (t == 1)).sum(); fn = (w * (p == 0) * (t == 1)).sum()
    tn = (w * (p == 0) * (t == 0)).sum(); fp = (w * (p == 1) * (t == 0)).sum()
    return tp / (tp + fn), tn / (tn + fp), (tp + fp) / w.sum(), (tp + fn) / w.sum()


def kappa(a, b):
    a, b = np.asarray(a, int), np.asarray(b, int)
    po = (a == b).mean()
    pe = a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
    return (po - pe) / (1 - pe) if pe < 1 else float("nan")


def agreement(probe):
    te = pd.read_csv(os.path.join(W, "test_notices.csv"))
    new = pipeline(te, probe)
    print("\nAgreement with the reference classification, 6,000 test notices")
    for per, idx in te.groupby("period").groups.items():
        r, n = te.loc[idx], new.loc[idx]
        out = []
        for lab, a, b in (("Christian symbol", r.p_relig >= .5, n.p_relig >= .5),
                          ("portrait", r.n_F > 0, n.n_F > 0),
                          ("any graphic", r.has_graphic == 1, n.has_graphic == 1)):
            out.append(f"{lab}: agreement {(a.values == b.values).mean():.2f} kappa {kappa(a, b):.2f}")
        print(f"  {per}: " + "; ".join(out))


def main():
    probe = load_probe(os.environ.get("PROBE", os.path.join(HERE, "..", "..", "model", "probe.pkl")))
    rec = pd.read_csv("data/validation/notice_sample.csv")
    hc = pd.read_csv("data/validation/notice_codes.tsv", sep="\t", na_values="NA")
    st = pd.read_csv(os.path.join(W, "strata_notices.csv"))
    pop = {(r.period, r.rel, r.por): r.population for r in st.itertuples()}
    new = pipeline(rec, probe)
    d = rec.join(new.add_suffix("_new")).merge(hc, on="idx")
    d.drop(columns=["image_filename"]).to_csv(os.path.join(W, "validation_notices.csv"), index=False)
    d = d.dropna(subset=["relig"])
    d["nr"] = (d.p_relig_new >= .5).astype(int)
    d["np_"] = (d.n_F_new > 0).astype(int)
    print(f"\nTable 2: {len(d)} coded notices; 95% intervals from 4,000 stratified bootstrap draws")
    rng = np.random.default_rng(1)
    g = list(d.groupby(STRATA))
    for lab, pc, tc in (("Christian symbol", "nr", "relig"), ("Portrait", "np_", "portrait")):
        B = []
        for _ in range(4000):
            x = pd.concat([gg.sample(len(gg), replace=True, random_state=int(rng.integers(1e9)))
                           for _, gg in g])
            B.append(rates(x, pop, pc, tc))
        B = np.array(B)
        est = rates(d, pop, pc, tc)
        lo, hi = np.nanpercentile(B, 2.5, 0), np.nanpercentile(B, 97.5, 0)
        print(f"  {lab:<17}" + "  ".join(
            f"{n} {e:.3f} [{a:.3f}, {b:.3f}]" for n, e, a, b in
            zip(["sens", "spec", "prev_model", "prev_coded"], est, lo, hi)))


if __name__ == "__main__":
    main()
    agreement(load_probe(os.environ.get("PROBE", os.path.join(HERE, "..", "..", "model", "probe.pkl"))))
