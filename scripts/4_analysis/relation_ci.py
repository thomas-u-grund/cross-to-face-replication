#!/usr/bin/env python3
"""Table 7: odds ratios per year with 95% confidence intervals, by producer group.

Binomial GLM on outlet x year cells with n >= 5 within each group, outlet fixed effects,
standard errors clustered by outlet (as in analyse_relation.py); the interval is
exp(b +/- 1.96 se). Also reports whether the intervals overlap for every pair of groups.

    python3 relation_ci.py RELATION_CELLS_CSV
"""
import itertools, sys
import numpy as np, pandas as pd, statsmodels.api as sm

ORDER = ["spouse_only", "sibling_only", "spouse_desc", "desc_only", "grandchild_only", "parent"]
LABEL = {"parent": "Parents (child died)", "spouse_only": "Spouse alone",
         "sibling_only": "Siblings alone", "spouse_desc": "Spouse with descendants",
         "desc_only": "Descendants alone", "grandchild_only": "Grandchildren alone"}

d = pd.read_csv(sys.argv[1])
d = d[d.relation.isin(ORDER)]
res = {}
print(f"  {'signing group':<26}{'notices':>9}{'in model':>10}{'OR/yr':>9}{'95% CI':>18}{'p':>10}")
for r in ORDER:
    sub = d[d.relation == r]
    m_sub = sub[sub.n >= 5]
    X = pd.DataFrame({"t": m_sub.year - 2010})
    X = pd.concat([X, pd.get_dummies(m_sub.publisher, prefix="p", drop_first=True, dtype=float)], axis=1)
    X = sm.add_constant(X, has_constant="add").astype(float)
    y = np.column_stack([m_sub.relig, m_sub.n - m_sub.relig])
    m = sm.GLM(y, X, family=sm.families.Binomial()).fit(
        cov_type="cluster", cov_kwds={"groups": m_sub.publisher.values})
    b, se = m.params["t"], m.bse["t"]
    lo, hi = np.exp(b - 1.96 * se), np.exp(b + 1.96 * se)
    res[r] = (lo, hi)
    print(f"  {LABEL[r]:<26}{int(sub.n.sum()):>9,}{int(m_sub.n.sum()):>10,}{np.exp(b):>9.4f}"
          f"   ({lo:.4f}-{hi:.4f}){m.pvalues['t']:>10.2g}")
bad = [(LABEL[a], LABEL[b]) for a, b in itertools.combinations(ORDER, 2)
       if res[a][1] < res[b][0] or res[b][1] < res[a][0]]
print("\npairs with non-overlapping intervals:", bad if bad else "none")
