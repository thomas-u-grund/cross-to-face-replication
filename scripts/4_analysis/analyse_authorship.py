#!/usr/bin/env python3
"""Kitagawa decomposition of the aggregate decline, and the authorship split.

The decomposition answers the question the design can actually answer: how much
of the 2010-2025 change is attributable to a shifting cohort composition of
deaths, and how much to change within cohort strata. It is NOT an APC
identification.

  R_t = sum_c w_ct * r_ct
  dR  = sum_c (w1-w0)(r1+r0)/2    <- composition
      + sum_c (r1-r0)(w1+w0)/2    <- within-stratum rate change
"""
import numpy as np
import pandas as pd

A = "work/analysis"
d = pd.read_csv(f"{A}/authorship_cells.csv")
print(f"cells {len(d):,}   notices {d.n.sum():,}")


def kitagawa(df, strat, y0=2010, y1=2025, num="relig", den="vis_n"):
    g = (df[df[den] > 0].groupby([strat, "year"])[[num, den]].sum().reset_index())
    out = {}
    for y in (y0, y1):
        s = g[g.year == y]
        tot = s[den].sum()
        out[y] = {r[strat]: (r[den] / tot, r[num] / r[den]) for _, r in s.iterrows()}
    keys = sorted(set(out[y0]) | set(out[y1]))
    comp = rate = 0.0
    for k in keys:
        w0, r0 = out[y0].get(k, (0.0, 0.0))
        w1, r1 = out[y1].get(k, (0.0, 0.0))
        comp += (w1 - w0) * (r1 + r0) / 2
        rate += (r1 - r0) * (w1 + w0) / 2
    R0 = sum(w * r for w, r in out[y0].values())
    R1 = sum(w * r for w, r in out[y1].values())
    return R0 * 100, R1 * 100, comp * 100, rate * 100


print("\n=== KITAGAWA DECOMPOSITION: religious iconography, 2010 -> 2025 ===")
k = d[d.cohort != "unknown"]
R0, R1, comp, rate = kitagawa(k, "cohort")
tot = R1 - R0
print(f"  strata = decedent birth decade, notices with a parsed birth year")
print(f"  observed  {R0:.1f}% -> {R1:.1f}%   total change {tot:+.1f} pp")
print(f"  due to COHORT COMPOSITION of deaths : {comp:+.2f} pp  ({100*comp/tot:.1f}% of total)")
print(f"  due to CHANGE WITHIN cohort strata  : {rate:+.2f} pp  ({100*rate/tot:.1f}% of total)")

kk = k[k.author.isin(["spouse", "spouse+desc", "descendant"])]
R0b, R1b, compb, rateb = kitagawa(kk, "cohort")
print(f"\n  restricted to notices with identifiable authorship:")
print(f"  observed  {R0b:.1f}% -> {R1b:.1f}%   composition {compb:+.2f} pp "
      f"({100*compb/(R1b-R0b):.1f}%)   within {rateb:+.2f} pp ({100*rateb/(R1b-R0b):.1f}%)")

print("\n=== AUTHORSHIP: who signs the notice? ===")
a = d.groupby("author").agg(n=("n", "sum"), vis=("vis_n", "sum"), rel=("relig", "sum"),
                            an=("age_n", "sum"), asum=("age_sum", "sum"))
a["share"] = 100 * a.n / a.n.sum()
a["religious"] = 100 * a.rel / a.vis
a["mean_age"] = a.asum / a.an
print(a[["n", "share", "religious", "mean_age"]].round(1).to_string())

print("\n=== THE KEY TEST: does the decline hold where the author is the")
print("    decedent's OWN generation (a surviving spouse)? ===")
print(f"{'author group':<22}{'2010':>8}{'2025':>8}{'pp/yr':>9}{'x':>7}{'n':>12}")
for grp, lab in [(["spouse", "spouse+desc"], "spouse present"),
                 (["descendant"], "descendants only"),
                 (["none"], "no marker")]:
    s = d[d.author.isin(grp)].groupby("year").agg(v=("vis_n", "sum"), r=("relig", "sum"),
                                                  n=("n", "sum"))
    s = s[s.v >= 2000]
    if len(s) < 10:
        continue
    v = 100 * s.r / s.v
    b = np.polyfit(s.index, v, 1)[0]
    print(f"{lab:<22}{v.iloc[0]:>7.1f}%{v.iloc[-1]:>7.1f}%{b:>9.2f}{v.iloc[-1]/v.iloc[0]:>7.2f}"
          f"{int(s.n.sum()):>12,}")

print("\n=== spouse-authored, within birth cohort ===")
sp = d[d.author.isin(["spouse", "spouse+desc"]) & (d.cohort != "unknown")]
for coh in ["1930s", "1940s", "1950s"]:
    s = sp[sp.cohort == coh].groupby("year").agg(v=("vis_n", "sum"), r=("relig", "sum"))
    s = s[s.v >= 800]
    if len(s) < 10:
        continue
    v = 100 * s.r / s.v
    print(f"  born {coh}: {v.iloc[0]:5.1f}% -> {v.iloc[-1]:5.1f}%   "
          f"({np.polyfit(s.index, v, 1)[0]:+.2f} pp/yr)   x{v.iloc[-1]/v.iloc[0]:.2f}")
