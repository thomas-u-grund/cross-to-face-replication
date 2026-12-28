#!/usr/bin/env python3
"""Longitudinal analysis of the notice corpus. Descriptives and trends first,
then models.

The panel is unbalanced - not every outlet covers every year - so the raw
pooled trend confounds real change with changing composition. Everything below
is therefore reported twice: on the full panel, and on the balanced subsample of
outlets present in all 16 years.
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm

pd.set_option("display.width", 200)
P = "work/analysis"
d = pd.read_csv(f"{P}/publisher_year_panel.csv")
d["yr_c"] = d["year"] - 2010

OUTCOMES = {"relig": "religious icon", "portrait": "portrait of deceased",
            "graphic": "any graphic", "sky": "sky / landscape", "plant": "plant"}

print("=" * 78)
print("A. DESCRIPTIVES")
print("=" * 78)
print(f"cells {len(d)}   publishers {d.publisher.nunique()}   "
      f"years {d.year.min()}-{d.year.max()}   notices {d.n.sum():,}")

cov = d.groupby("publisher").year.nunique()
full = sorted(cov[cov == 16].index)
bal = d[d.publisher.isin(full) & (d.n >= 100)]
bal_full = sorted(bal.groupby("publisher").year.nunique().pipe(lambda s: s[s == 16]).index)
bal = d[d.publisher.isin(bal_full)]
print(f"\npublishers covering all 16 years        : {len(full)}")
print(f"balanced subsample (>=100 notices/year) : {len(bal_full)} publishers, "
      f"{len(bal)} cells, {bal.n.sum():,} notices")

print("\n--- cells and notices per year ---")
g = d.groupby("year").agg(publishers=("publisher", "nunique"), notices=("n", "sum"))
g["bal_pubs"] = bal.groupby("year").publisher.nunique()
print(g.to_string())


def rate_ci(succ, n):
    p = succ / n
    se = np.sqrt(p * (1 - p) / n)
    return p, p - 1.96 * se, p + 1.96 * se


print("\n--- trend: full panel vs balanced subsample (%) ---")
rows = []
for y in sorted(d.year.unique()):
    a, b = d[d.year == y], bal[bal.year == y]
    r = {"year": y}
    for k in OUTCOMES:
        r[f"{k}_full"] = 100 * a[k].sum() / a.n.sum()
        r[f"{k}_bal"] = 100 * b[k].sum() / b.n.sum() if len(b) else np.nan
    rows.append(r)
t = pd.DataFrame(rows).set_index("year")
print(t[["relig_full", "relig_bal", "portrait_full", "portrait_bal",
         "graphic_full", "graphic_bal"]].round(1).to_string())

print("\n--- between- vs within-publisher variance in religious rate ---")
d["p_rel"] = d.relig / d.n
pm = d.groupby("publisher").p_rel.mean()
between = pm.std()
within = d.groupby("publisher").p_rel.std().mean()
print(f"SD between publishers (of publisher means) : {100*between:.2f} pp")
print(f"mean SD within publisher (across years)    : {100*within:.2f} pp")
print(f"ratio within/between                       : {within/between:.2f}")

print("\n--- per-publisher linear trend in religious rate (pp/year) ---")
sl = []
for pub, gg in d[d.n >= 100].groupby("publisher"):
    if gg.year.nunique() < 8:
        continue
    b1 = np.polyfit(gg.year, 100 * gg.p_rel, 1)[0]
    sl.append((pub, b1, gg.year.nunique()))
sl = pd.DataFrame(sl, columns=["publisher", "slope", "years"]).sort_values("slope")
print(f"publishers with >=8 years: {len(sl)}   negative slopes: {(sl.slope<0).sum()}")
print(f"median {sl.slope.median():+.2f} pp/yr   IQR "
      f"[{sl.slope.quantile(.25):+.2f}, {sl.slope.quantile(.75):+.2f}]   "
      f"range [{sl.slope.min():+.2f}, {sl.slope.max():+.2f}]")
print("\nsteepest declines / shallowest:")
print(sl.head(5).to_string(index=False))
print(sl.tail(3).to_string(index=False))

print("\n" + "=" * 78)
print("B. MODELS  (binomial GLM on publisher-year cells; cell = trials,")
print("   equivalent to notice-level logistic regression; SEs clustered by publisher)")
print("=" * 78)


def fit(df, outcome, terms, label):
    y = np.column_stack([df[outcome].values, (df.n - df[outcome]).values]).astype(float)
    X = sm.add_constant(terms, has_constant="add")
    m = sm.GLM(y, X, family=sm.families.Binomial()).fit(
        cov_type="cluster", cov_kwds={"groups": df.publisher.astype("category").cat.codes})
    print(f"\n[{label}]  n cells={len(df)}  notices={int(df.n.sum()):,}")
    return m


def show(m, names, only=None):
    for nm in (only or names):
        if nm not in m.params.index if hasattr(m.params, "index") else False:
            continue
    tbl = pd.DataFrame({"coef": m.params, "se": m.bse, "z": m.tvalues, "p": m.pvalues})
    tbl["OR"] = np.exp(tbl.coef)
    tbl["OR_lo"] = np.exp(tbl.coef - 1.96 * tbl.se)
    tbl["OR_hi"] = np.exp(tbl.coef + 1.96 * tbl.se)
    keep = [i for i in tbl.index if only is None or any(k in str(i) for k in only)]
    print(tbl.loc[keep, ["coef", "se", "p", "OR", "OR_lo", "OR_hi"]].round(4).to_string())


use = d[d.n >= 100].copy()
pub_d = pd.get_dummies(use.publisher, prefix="pub", drop_first=True).astype(float)

# M1 pooled
X1 = pd.DataFrame({"yr_c": use.yr_c.values})
m1 = fit(use, "relig", X1, "M1 religious ~ year, pooled")
show(m1, X1.columns, only=["yr_c"])

# M2 within (publisher FE)
X2 = pd.concat([X1.set_index(use.index), pub_d], axis=1)
m2 = fit(use, "relig", X2, "M2 religious ~ year + publisher FE  <- within estimator")
show(m2, X2.columns, only=["yr_c"])

# M3 year as factor, to test linearity
yf = pd.get_dummies(use.year, prefix="y", drop_first=True).astype(float)
X3 = pd.concat([yf.set_index(use.index), pub_d], axis=1)
m3 = fit(use, "relig", X3, "M3 religious ~ year factor + publisher FE")
print("  log-odds vs 2010 (selected):")
show(m3, X3.columns, only=["y_2013", "y_2016", "y_2019", "y_2022", "y_2025"])
print(f"  LR vs linear: deviance {m3.deviance:.0f} vs {m2.deviance:.0f} "
      f"(df {m3.df_model} vs {m2.df_model})")

# M4 region interaction
reg = use[use.region != "Unclassified"].copy()
rd = pd.get_dummies(reg.region, prefix="r", drop_first=True).astype(float)
inter = rd.mul(reg.yr_c.values, axis=0).add_prefix("yrX_")
X4 = pd.concat([pd.DataFrame({"yr_c": reg.yr_c.values}, index=reg.index), rd, inter,
                pd.get_dummies(reg.publisher, prefix="pub", drop_first=True).astype(float)],
               axis=1)
m4 = fit(reg, "relig", X4, "M4 religious ~ year x region + publisher FE")
show(m4, X4.columns, only=["yr_c", "yrX_"])

# M5/M6 the substitution and attrition counterparts
for out, lab in [("portrait", "M5 portrait ~ year + publisher FE"),
                 ("graphic", "M6 any graphic ~ year + publisher FE  <- attrition test"),
                 ("sky", "M7 sky/landscape ~ year + publisher FE")]:
    mm = fit(use, out, X2, lab)
    show(mm, X2.columns, only=["yr_c"])

print("\n--- substitution, within publisher: does portrait gain track religious loss? ---")
w = use.copy()
w["p_rel"] = w.relig / w.n
w["p_por"] = w.portrait / w.n
for c in ["p_rel", "p_por"]:
    w[c + "_dm"] = w[c] - w.groupby("publisher")[c].transform("mean")
r = np.corrcoef(w.p_rel_dm, w.p_por_dm)[0, 1]
print(f"within-publisher correlation r(religious, portrait) = {r:+.3f}  (n={len(w)} cells)")
b = np.polyfit(w.p_por_dm, w.p_rel_dm, 1)[0]
print(f"within-publisher slope: {b:+.2f} pp religious per pp portrait")

# Tables 4 and 5, text rows: the same within-outlet model on notices with text
print("\n--- text markers ~ year + publisher FE (cells with >= 100 notices with text) ---")
tx = d[d.txt_n >= 100].copy()
tx["n"] = tx.txt_n
tx_pub = pd.get_dummies(tx.publisher, prefix="pub", drop_first=True).astype(float)
Xt = pd.concat([pd.DataFrame({"yr_c": tx.yr_c.values}, index=tx.index), tx_pub], axis=1)
for out in ("cath_rit", "transcend", "clergy", "second"):
    mt = fit(tx, out, Xt, f"{out} ~ year + publisher FE")
    show(mt, Xt.columns, only=["yr_c"])
    print(f"  fifteen-year odds multiplier x{np.exp(15 * mt.params['yr_c']):.2f}")

# Catholic ritual vocabulary without the pandemic years 2020-21
tn = tx[~tx.year.isin([2020, 2021])]
Xn = pd.concat([pd.DataFrame({"yr_c": tn.yr_c.values}, index=tn.index),
                pd.get_dummies(tn.publisher, prefix="pub", drop_first=True).astype(float)], axis=1)
mn = fit(tn, "cath_rit", Xn, "cath_rit ~ year + publisher FE, without 2020-21")
show(mn, Xn.columns, only=["yr_c"])
print(f"  fifteen-year odds multiplier x{np.exp(15 * mn.params['yr_c']):.2f}")
