#!/usr/bin/env python3
"""Draw the auxiliary training notices and write the sampling strata.

Reads data/reference/<outlet>/vision_<year>.csv, a per-notice classification of the corpus
with the same columns as work/vision.
Train: notices given exactly one classified candidate there (n_cand == 1 and one class
       count == 1), with that class as label. Up to PER_CLASS per class, spread evenly
       over the three periods. Only the bird (B) and sky (S) crops are used later.
Test:  2,000 notices per period (not used for the paper's tables).
Excluded: the 300 notice-validation notices and every notice that could be the source of
one of the 540 validation crops.
Writes, under work/training/: train_notices.csv, test_notices.csv, strata_crops.csv and
strata_notices.csv (population of each validation sampling stratum).
"""
import glob, os
import numpy as np
import pandas as pd

P = "."
HERE = os.path.dirname(os.path.abspath(__file__))
CLASSES = ["B", "C", "E", "F", "P", "S", "T", "X"]
PER_CLASS = 2400
TEST_PER_PERIOD = 2000
SEED = 20261226


def period(y):
    return np.where(y <= 2014, "2010-14", np.where(y <= 2019, "2015-19", "2020-25"))


def main():
    df = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"{P}/data/reference/*/vision_*.csv"))],
                   ignore_index=True)
    df["period"] = period(df.year.values)
    print(f"{len(df):,} notices in data/reference")

    rec = pd.read_csv("data/validation/notice_sample.csv")
    excl = set(zip(rec.publisher, rec.year, rec.image_filename))
    lab = pd.read_csv(f"{P}/data/validation/validation_labels.csv")
    keys = set(zip(lab.publisher, lab.year, lab.p_relig.round(4)))
    k = list(zip(df.publisher, df.year, df.p_relig.round(4)))
    m_val = np.array([x in keys for x in k])
    m_ns = np.array([x in excl for x in zip(df.publisher, df.year, df.image_filename)])
    print(f"excluded: {m_ns.sum()} notice-validation notices, {m_val.sum()} possible crop sources")
    pool = df[~m_val & ~m_ns]

    rng = np.random.default_rng(SEED)
    test = pool.groupby("period", group_keys=False).apply(
        lambda g: g.sample(TEST_PER_PERIOD, random_state=int(rng.integers(1 << 31))))
    rest = pool.drop(test.index)
    cnt = rest[["n_" + c for c in CLASSES]].sum(1)
    single = rest[(rest.n_cand == 1) & (cnt == 1)].copy()
    single["label"] = single.top_class
    parts = []
    for c in CLASSES:
        for per in ("2010-14", "2015-19", "2020-25"):
            g = single[(single.label == c) & (single.period == per)]
            n = min(len(g), PER_CLASS // 3)
            parts.append(g.sample(n, random_state=int(rng.integers(1 << 31))))
    train = pd.concat(parts)
    print("training notices per class:", train.label.value_counts().to_dict())
    cols = ["publisher", "year", "period", "image_filename", "n_regions", "n_cand", "has_graphic",
            "p_relig", "top_class"] + ["n_" + c for c in CLASSES]
    train[cols + ["label"]].to_csv(os.path.join("work", "training", "train_notices.csv"), index=False)
    test[cols].to_csv(os.path.join("work", "training", "test_notices.csv"), index=False)
    # population of each validation sampling stratum
    df["rel"] = (df.p_relig >= 0.5).astype(int)
    df["por"] = (df.n_F > 0).astype(int)
    df.groupby(["period", "rel"]).size().rename("population").to_csv(
        os.path.join("work", "training", "strata_crops.csv"))
    df.groupby(["period", "rel", "por"]).size().rename("population").to_csv(
        os.path.join("work", "training", "strata_notices.csv"))
    print(f"test {len(test):,}  train {len(train):,}")


if __name__ == "__main__":
    main()
