#!/usr/bin/env python3
"""Train the probe on the 540 validation crops coded by two coders; Table 1.

Labels: the eleven coder categories map to the eight classes
  cross, crossplant, hands, angel -> C;  plant -> P;  animal -> B;  scene -> S;
  portrait -> F;  emblem -> E;  text -> T;  unclear -> X.
Where the coders agree, or differ within one class, that class. Where only coder 1 coded,
coder 1. Where they differ across classes, the category consistent with the binary flag
in validation_labels.csv (column "true") if exactly one is, otherwise coder 1's.
Bird and sky are thin among the 540, so 300 auxiliary crops of each (train_aux.py) are
added to training, never to testing.

Probes: L2 logistic regression, C = 3, class-balanced weights; an eight-class probe and a
binary probe (C against the rest).
Table 1: 5-fold cross-validation stratified by period x label, repeated 10 times; every crop
is predicted only by probes that did not see it. Sensitivity, specificity and PPV by period,
reweighted to the corpus by the sampling strata; the table reports the mean over the 10
repetitions. Leave-one-period-out is printed as a further check.
Writes work/training/eval_handcoded_cv.csv, eval_handcoded_oof.csv (out-of-fold
probabilities, read by 4_analysis/validation_tables.py) and probe.pkl (the final probe,
fit on all crops; model/probe.pkl is this file).
Inputs: data/validation/validation_labels.csv, codes_both.csv, crops/NNNN.png;
work/training/train_embeddings.npz, strata_crops.csv. Coder column names: CODER1_COL,
CODER2_COL (default coder1, coder2).
"""
import os, sys, pickle, datetime
import numpy as np
import pandas as pd
from PIL import Image
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import roc_auc_score

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vision_lib import embed, CLASSES, MODEL

P = "."
HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.join("work", "training")
MAP = {"cross": "C", "crossplant": "C", "hands": "C", "angel": "C", "plant": "P", "animal": "B",
       "scene": "S", "portrait": "F", "emblem": "E", "text": "T", "unclear": "X"}
# Column names of the two coders in codes_both.csv (set CODER1_COL / CODER2_COL if they differ).
CODER1 = os.environ.get("CODER1_COL", "coder1")
CODER2 = os.environ.get("CODER2_COL", "coder2")
N_AUX = 300        # auxiliary crops added per thin class (B, S)
C_REG = float(os.environ.get("C_REG", "3.0"))


def weighted(pred, true, w):
    tp = (w * (pred == 1) * (true == 1)).sum(); fn = (w * (pred == 0) * (true == 1)).sum()
    tn = (w * (pred == 0) * (true == 0)).sum(); fp = (w * (pred == 1) * (true == 0)).sum()
    return dict(sens=tp / (tp + fn), spec=tn / (tn + fp), ppv=tp / (tp + fp) if tp + fp else np.nan)


def fit(X, y):
    multi = LogisticRegression(C=C_REG, class_weight="balanced", max_iter=5000).fit(X, y)
    binm = LogisticRegression(C=C_REG, class_weight="balanced", max_iter=5000).fit(X, (y == "C").astype(int))
    return multi, binm


def main():
    lab = pd.read_csv(f"{P}/data/validation/validation_labels.csv")
    codes = pd.read_csv("data/validation/codes_both.csv")
    d = lab.merge(codes, on="idx")
    rel = lambda c: int(MAP.get(c, "") == "C")
    lbl, how = [], []
    for r in d.itertuples():
        a = getattr(r, CODER1); b = getattr(r, CODER2)
        b = b if isinstance(b, str) else ""
        if not b or a == b:
            lbl.append(MAP[a]); how.append("agree" if b else "coder 1 only")
        elif MAP[a] == MAP[b]:
            lbl.append(MAP[a]); how.append("same class")
        elif rel(a) == r.true and rel(b) != r.true:
            lbl.append(MAP[a]); how.append("coder 1 (matches flag)")
        elif rel(b) == r.true and rel(a) != r.true:
            lbl.append(MAP[b]); how.append("coder 2 (matches flag)")
        else:
            lbl.append(MAP[a]); how.append("coder 1 (default)")
    d["y"] = lbl; d["resolved"] = how
    print("label resolution:", d.resolved.value_counts().to_dict())
    print("classes among the 540:", d.y.value_counts().to_dict())
    print("binary label vs the 'true' column: agree", int(((d.y == "C").astype(int) == d.true).sum()), "of 540")

    crops = [Image.open(os.path.join("data/validation/crops", f"{i:04d}.png")).convert("RGB") for i in d.idx]
    X = embed(crops)
    aux = np.load(os.path.join(W, "train_embeddings.npz"))
    rng = np.random.default_rng(7)
    ai = np.concatenate([rng.choice(np.flatnonzero(aux["y"] == c), N_AUX, replace=False) for c in ("B", "S")])
    Xa, ya = aux["X"][ai], aux["y"][ai]

    strata = pd.read_csv(os.path.join(W, "strata_crops.csv"))
    pop = {(r.period, "pred_pos" if r.rel else "pred_neg"): r.population for r in strata.itertuples()}
    ns = d.groupby(["period", "pred"]).size().to_dict()
    d["w"] = [pop[(p, q)] / ns[(p, q)] for p, q in zip(d.period, d.pred)]
    yb = (d.y == "C").astype(int).values
    strat = d.period + "_" + yb.astype(str)

    reps = 10
    P_oof = np.zeros((reps, len(d)))
    C_oof = np.empty((reps, len(d)), dtype=object)
    for rep in range(reps):
        for tr, te in StratifiedKFold(5, shuffle=True, random_state=rep).split(X, strat):
            multi, binm = fit(np.vstack([X[tr], Xa]), np.concatenate([d.y.values[tr], ya]))
            P_oof[rep, te] = binm.predict_proba(X[te])[:, 1]
            C_oof[rep, te] = multi.predict(X[te])
    rows = []
    for rep in range(reps):
        pred = (P_oof[rep] >= .5).astype(int)
        for per in ("2010-14", "2015-19", "2020-25", "all"):
            m = (d.period == per).values if per != "all" else np.ones(len(d), bool)
            rows.append(dict(rep=rep, period=per, **weighted(pred[m], yb[m], d.w.values[m]),
                             auc=roc_auc_score(yb[m], P_oof[rep][m]),
                             multi_acc=(C_oof[rep][m] == d.y.values[m]).mean()))
    cv = pd.DataFrame(rows).groupby("period").agg(["mean", "min", "max"]).drop(columns="rep")
    print("\n=== 5-fold CV (10 repetitions) on the 540 validation crops, reweighted to the corpus ===")
    print(cv.round(3).to_string())
    cv.round(4).to_csv(os.path.join(W, "eval_handcoded_cv.csv"))
    pd.DataFrame({"idx": d.idx, "period": d.period, "y": d.y, "p_oof_mean": P_oof.mean(0)}).to_csv(
        os.path.join(W, "eval_handcoded_oof.csv"), index=False)
    # leave one period out
    print("\nleave-one-period-out (train on two periods, test on the third):")
    for per in ("2010-14", "2015-19", "2020-25"):
        m = (d.period == per).values
        multi, binm = fit(np.vstack([X[~m], Xa]), np.concatenate([d.y.values[~m], ya]))
        p = binm.predict_proba(X[m])[:, 1]
        r = weighted((p >= .5).astype(int), yb[m], d.w.values[m])
        print(f"  {per}: sens {r['sens']:.3f}  spec {r['spec']:.3f}  ppv {r['ppv']:.3f}  AUC {roc_auc_score(yb[m], p):.3f}")
    multi, binm = fit(np.vstack([X, Xa]), np.concatenate([d.y.values, ya]))
    probe = {"multi": multi, "bin": binm,
             "meta": {"classes": CLASSES, "clip_model": MODEL, "C": C_REG,
                      "labels": "540 crops coded by two coders (eleven categories mapped to eight); "
                                f"plus {N_AUX} auxiliary crops each for B and S",
                      "n_train": {c: int((d.y == c).sum()) + (N_AUX if c in ("B", "S") else 0) for c in CLASSES},
                      "trained": datetime.date.today().isoformat(),
                      "sklearn": __import__("sklearn").__version__}}
    with open(os.path.join(W, "probe.pkl"), "wb") as fh:
        pickle.dump(probe, fh)
    print("wrote work/training/probe.pkl")


if __name__ == "__main__":
    main()
