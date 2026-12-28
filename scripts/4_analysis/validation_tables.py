#!/usr/bin/env python3
"""Table S2: measurement-error correction of the decline (Rogan-Gladen), with a bootstrap.

Labels: the 540 validation crops (label rule in 3_images/train_probe.py), religious = class C.
Predictions: the out-of-fold probability from train_probe.py, averaged over its 10
cross-validation repetitions, thresholded at 0.5. Weights: population of each sampling
stratum (period x predicted positive/negative). Raw prevalence: Christian-symbol share by
period in the panel. Sensitivity and specificity by period, the corrected 2010-14 and
2020-25 prevalence, their ratio with a 2,000-draw stratified bootstrap interval, and the
share of draws in which the correction steepens the decline.

    python3 validation_tables.py PANEL_CSV OOF_CSV LABELS_CSV STRATA_CSV OUT_JSON
"""
import json, sys
import numpy as np
import pandas as pd

EXCL = {"rz_trauer_de", "www_trauer_lueneburg_de"}
panel, oof, labf, strf, out = sys.argv[1:6]
lab = pd.read_csv(labf)
o = pd.read_csv(oof)
d = lab.merge(o[["idx", "y", "p_oof_mean"]], on="idx")
d["true"] = (d.y == "C").astype(int)
d["pred_model"] = (d.p_oof_mean >= 0.5).astype(int)
st = pd.read_csv(strf)
pop = {(r.period, "pred_pos" if r.rel else "pred_neg"): r.population for r in st.itertuples()}
pan = pd.read_csv(panel)
pan = pan[~pan.publisher.isin(EXCL)]
pan["period"] = np.where(pan.year <= 2014, "2010-14", np.where(pan.year <= 2019, "2015-19", "2020-25"))
raw = (pan.groupby("period").relig.sum() / pan.groupby("period").n.sum()).to_dict()


def rates(x, col):
    ns = x.groupby(["period", "pred"]).size().to_dict()
    w = np.array([pop[k] / ns[k] for k in zip(x.period, x.pred)])
    p, t = x[col].values, x.true.values
    tp = (w * (p == 1) * (t == 1)).sum(); fn = (w * (p == 0) * (t == 1)).sum()
    tn = (w * (p == 0) * (t == 0)).sum(); fp = (w * (p == 1) * (t == 0)).sum()
    return tp / (tp + fn), tn / (tn + fp), tp / (tp + fp) if tp + fp else np.nan


def rg(p, se, sp):
    return (p + sp - 1) / (se + sp - 1)


R = {"raw_prevalence": {k: round(100 * v, 2) for k, v in raw.items()}}
rng = np.random.default_rng(2000)
cells = list(d.groupby(["period", "pred"]))
for who in ("model",):
    t1 = {}
    for per, x in d.groupby("period"):
        se, sp, ppv = rates(x, "pred_" + who)
        t1[per] = {"sens": round(se, 3), "spec": round(sp, 3), "ppv": round(ppv, 3)}
    # S4: correct the first and last period
    a, z = t1["2010-14"], t1["2020-25"]
    c0 = rg(raw["2010-14"], a["sens"], a["spec"]); c1 = rg(raw["2020-25"], z["sens"], z["spec"])
    ratios = []
    for b in range(2000):
        x = pd.concat([g.sample(len(g), replace=True, random_state=int(rng.integers(1 << 31))) for _, g in cells])
        se0, sp0, _ = rates(x[x.period == "2010-14"], "pred_" + who)
        se1, sp1, _ = rates(x[x.period == "2020-25"], "pred_" + who)
        ratios.append(rg(raw["2020-25"], se1, sp1) / rg(raw["2010-14"], se0, sp0))
    ratios = np.array(ratios)
    rawratio = raw["2020-25"] / raw["2010-14"]
    t1["S4"] = {"raw_2010_14": round(100 * raw["2010-14"], 1), "raw_2020_25": round(100 * raw["2020-25"], 1),
                "raw_ratio": round(rawratio, 2), "corr_2010_14": round(100 * c0, 1),
                "corr_2020_25": round(100 * c1, 1), "corr_ratio": round(c1 / c0, 2),
                "ci": [round(float(np.nanpercentile(ratios, 2.5)), 2), round(float(np.nanpercentile(ratios, 97.5)), 2)],
                "share_draws_steepen": round(float(np.mean(ratios < rawratio)), 2)}
    # with perfect final-period specificity: corrected 2020-25 prevalence, and the final-period
    # sensitivity at which the corrected series would be flat
    t1["S4"]["corr_2020_25_perfect_spec"] = round(100 * raw["2020-25"] / z["sens"], 1)
    t1["S4"]["sens_for_flat_series"] = round(raw["2020-25"] / c0, 2)
    R[who] = t1
json.dump(R, open(out, "w"), indent=1)
print(json.dumps(R, indent=1))
