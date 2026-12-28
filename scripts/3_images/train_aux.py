#!/usr/bin/env python3
"""Embed the auxiliary training crops (bird and sky labels for train_probe.py).

For every notice in work/training/train_notices.csv, stage 1 is run; if it finds exactly
one classifiable candidate, that crop gets the notice's label. Writes
work/training/train_embeddings.npz (CLIP embeddings, labels, period). It also fits a probe
on these crops alone (work/training/probe_aux.pkl), which the paper does not use.
"""
import os, pickle, sys, time, datetime
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.metrics import balanced_accuracy_score, roc_auc_score

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vision_lib import embed, CLASSES, MODEL
from stage1_crops import run

P = "."
HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    tr = pd.read_csv(os.path.join("work", "training", "train_notices.csv"))
    paths = [f"{P}/data/images/{r.publisher}/{r.year}/{r.image_filename}" for r in tr.itertuples()]
    lab = dict(zip(paths, tr.label))
    per = dict(zip(paths, tr.period))
    npz = os.path.join("work", "training", "train_embeddings.npz")
    if not os.path.exists(npz):
        t0 = time.time()
        crops, y, pp, kept = [], [], [], 0
        n1 = 0
        for k, (path, nreg, ncand, cs) in enumerate(run(paths)):
            if len(cs) == 1:
                crops.append(cs[0]); y.append(lab[path]); pp.append(per[path]); n1 += 1
            if (k + 1) % 4000 == 0:
                print(f"  stage 1: {k+1:,}/{len(paths):,}  single-candidate agreement {n1:,}  "
                      f"{time.time()-t0:.0f}s", flush=True)
        print(f"stage 1 done: {len(crops):,} of {len(paths):,} training notices have exactly one "
              f"candidate in stage 1 ({time.time()-t0:.0f}s)")
        X = embed(crops)
        np.savez_compressed(npz, X=X, y=np.array(y), period=np.array(pp))
    d = np.load(npz)
    X, y, pp = d["X"], d["y"], d["period"]
    print("training crops per class:", dict(zip(*np.unique(y, return_counts=True))))

    skf = StratifiedKFold(5, shuffle=True, random_state=1)
    best = None
    for C in (0.3, 1.0, 3.0, 10.0):
        m = LogisticRegression(C=C, class_weight="balanced", max_iter=3000)
        pred = cross_val_predict(m, X, y, cv=skf)
        ba = balanced_accuracy_score(y, pred)
        yb = (y == "C").astype(int)
        pb = cross_val_predict(LogisticRegression(C=C, class_weight="balanced", max_iter=3000),
                               X, yb, cv=skf, method="predict_proba")[:, 1]
        auc = roc_auc_score(yb, pb)
        print(f"  C={C:<5} 5-fold CV: balanced accuracy {ba:.3f}  AUC(C vs rest) {auc:.3f}")
        if best is None or ba > best[1]:
            best = (C, ba, auc, pred)
    C = best[0]
    print(f"chosen C={C}")
    pred = best[3]
    cm = pd.crosstab(pd.Series(y, name="label"), pd.Series(pred, name="predicted (CV)"))
    print(cm.to_string())
    multi = LogisticRegression(C=C, class_weight="balanced", max_iter=3000).fit(X, y)
    binm = LogisticRegression(C=C, class_weight="balanced", max_iter=3000).fit(X, (y == "C").astype(int))
    probe = {"multi": multi, "bin": binm,
             "meta": {"classes": CLASSES, "clip_model": MODEL, "C": C,
                      "n_train": {c: int((y == c).sum()) for c in CLASSES},
                      "labels": "auxiliary crops (single-candidate notices of the reference classification)",
                      "cv_balanced_accuracy": round(best[1], 4), "cv_auc_bin": round(best[2], 4),
                      "trained": datetime.date.today().isoformat(),
                      "sklearn": __import__("sklearn").__version__}}
    with open(os.path.join("work", "training", "probe_aux.pkl"), "wb") as fh:
        pickle.dump(probe, fh)
    print("wrote work/training/probe_aux.pkl and train_embeddings.npz")


if __name__ == "__main__":
    main()
