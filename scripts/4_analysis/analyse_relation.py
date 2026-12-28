#!/usr/bin/env python3
"""Commemorative content by the author's generational position."""
import numpy as np, pandas as pd, statsmodels.api as sm

P = "."
ORDER = ["parent", "spouse_only", "sibling_only", "spouse_desc", "desc_only", "grandchild_only"]
LABEL = {"parent": "Parents (child died)", "spouse_only": "Spouse alone",
         "sibling_only": "Siblings alone", "spouse_desc": "Spouse with descendants",
         "desc_only": "Descendants alone", "grandchild_only": "Grandchildren alone"}

d = pd.read_csv(f"{P}/work/analysis/relation_cells.csv")
d = d[d.relation.isin(ORDER)]
print(f"cells {len(d):,} | notices {d.n.sum():,} | publishers {d.publisher.nunique()}\n")

tot = d.groupby("relation").agg(n=("n","sum"), relig=("relig","sum"),
                                portrait=("portrait","sum"), plant=("plant","sum"),
                                second=("second","sum"),
                                chars=("chars","sum"))
print("Who writes, and what they print")
print(f"  {'signing group':<26}{'notices':>11}{'share':>8}{'religious':>11}{'portrait':>10}{'plant':>8}{'2nd person':>12}{'length':>8}")
for r in ORDER:
    if r not in tot.index: continue
    t = tot.loc[r]
    print(f"  {LABEL[r]:<26}{int(t.n):>11,}{t.n/tot.n.sum():>7.1%}"
          f"{t.relig/t.n:>10.1%}{t.portrait/t.n:>10.1%}{t.plant/t.n:>8.1%}{t.second/t.n:>11.1%}{t.chars/t.n:>8.0f}")

def slope(sub, col):
    """Publisher-fixed-effects binomial GLM; OR per year on `col`."""
    sub = sub[sub.n >= 5]
    X = pd.DataFrame({"t": sub.year - 2010})
    X = pd.concat([X, pd.get_dummies(sub.publisher, prefix="p", drop_first=True, dtype=float)], axis=1)
    X = sm.add_constant(X, has_constant="add").astype(float)
    y = np.column_stack([sub[col], sub.n - sub[col]])
    m = sm.GLM(y, X, family=sm.families.Binomial()).fit(
        cov_type="cluster", cov_kwds={"groups": sub.publisher.values})
    return np.exp(m.params["t"]), m.bse["t"], m.pvalues["t"]

print("\nDecline in religious iconography, by who wrote the notice")
print("  (binomial GLM, publisher fixed effects, SEs clustered by publisher)")
print(f"  {'signing group':<26}{'2010':>8}{'2025':>8}{'OR / year':>12}{'15-year':>10}{'p':>10}")
for r in ORDER:
    sub = d[d.relation == r]
    if sub.n.sum() < 3000: continue
    a = sub[sub.year == 2010]; b = sub[sub.year == 2025]
    o, se, p = slope(sub, "relig")
    print(f"  {LABEL[r]:<26}{a.relig.sum()/max(1,a.n.sum()):>7.1%}{b.relig.sum()/max(1,b.n.sum()):>8.1%}"
          f"{o:>12.4f}{o**15:>10.2f}{p:>10.2g}")

for col, title in (("portrait","Portrait photographs (class F)"),
                   ("second","Second-person address to the deceased")):
    print(f"\n{title}, same specification")
    print(f"  {'signing group':<26}{'2010':>8}{'2025':>8}{'OR / year':>12}")
    for r in ORDER:
        sub = d[d.relation == r]
        if sub.n.sum() < 3000: continue
        a = sub[sub.year == 2010]; b = sub[sub.year == 2025]
        o, _, _ = slope(sub, col)
        print(f"  {LABEL[r]:<26}{a[col].sum()/max(1,a.n.sum()):>7.1%}"
              f"{b[col].sum()/max(1,b.n.sum()):>8.1%}{o:>12.4f}")
