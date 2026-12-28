#!/usr/bin/env python3
"""Kitagawa decomposition inside producer groups.

The corpus-level decomposition holds the DECEDENT's birth cohort fixed, which
says nothing about the people who actually chose the symbols. Run inside
spouse-only and sibling-only notices, the producer's cohort is approximately
the decedent's, so a within-stratum residual there is change among people of
roughly fixed cohort - the sharpest form of the paper's claim.

Two outcomes. Religious iconography is selected from a supplied repertoire;
Catholic ritual vocabulary reports a Mass the family arranged, which no
pattern book can supply. If both decompose the same way the result does not
depend on the supply channel.

Endpoints are pooled into three-year windows because the producer subsets are
thin once crossed with birth decade; single-year endpoints are reported too.
"""
import csv
from collections import defaultdict

P = "work/analysis/relation_cohort_cells.csv"
GROUPS = ["spouse_only", "sibling_only", "spouse_desc", "desc_only",
          "grandchild_only", "parent"]
MIN_STRATUM = 30          # drop birth decades too thin to carry a rate


def load():
    rows = []
    with open(P, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            rows.append((r["relation"], int(r["year"]), int(r["cohort"]),
                         int(r["n"]), int(r["relig"]), int(r["cath_rit"])))
    return rows


def kitagawa(early, late, outcome_idx):
    """early/late: {cohort: (n, relig, cath_rit)}. Returns components in pp."""
    cohorts = sorted(set(early) | set(late))
    cohorts = [c for c in cohorts
               if early.get(c, (0,))[0] >= MIN_STRATUM
               and late.get(c, (0,))[0] >= MIN_STRATUM]
    if not cohorts:
        return None
    n1 = sum(early[c][0] for c in cohorts)
    n2 = sum(late[c][0] for c in cohorts)
    w1 = {c: early[c][0] / n1 for c in cohorts}
    w2 = {c: late[c][0] / n2 for c in cohorts}
    r1 = {c: early[c][outcome_idx] / early[c][0] for c in cohorts}
    r2 = {c: late[c][outcome_idx] / late[c][0] for c in cohorts}
    R1 = sum(w1[c] * r1[c] for c in cohorts)
    R2 = sum(w2[c] * r2[c] for c in cohorts)
    comp = sum((w2[c] - w1[c]) * (r1[c] + r2[c]) / 2 for c in cohorts)
    within = sum((r2[c] - r1[c]) * (w1[c] + w2[c]) / 2 for c in cohorts)
    return dict(R1=100*R1, R2=100*R2, total=100*(R2-R1), comp=100*comp,
                within=100*within, n1=n1, n2=n2, k=len(cohorts))


def collect(rows, group, years):
    d = defaultdict(lambda: [0, 0, 0])
    for rel, y, coh, n, rg, cr in rows:
        if rel == group and y in years:
            a = d[coh]
            a[0] += n; a[1] += rg; a[2] += cr
    return {c: tuple(v) for c, v in d.items()}


def report(rows, label, early_years, late_years):
    print(f"\n{'='*76}\n{label}\n{'='*76}")
    print(f"{'producer group':<18}{'outcome':<14}{'start':>7}{'end':>7}"
          f"{'total':>8}{'compos.':>9}{'within':>8}{'within%':>9}{'n':>9}")
    for g in GROUPS:
        e = collect(rows, g, early_years)
        l = collect(rows, g, late_years)
        for idx, name in ((1, "religious"), (2, "Catholic rit.")):
            k = kitagawa(e, l, idx)
            if not k or abs(k["total"]) < 1e-9:
                print(f"{g:<18}{name:<14}  insufficient strata")
                continue
            share = 100 * k["within"] / k["total"]
            print(f"{g:<18}{name:<14}{k['R1']:>6.1f}%{k['R2']:>6.1f}%"
                  f"{k['total']:>8.1f}{k['comp']:>9.2f}{k['within']:>8.2f}"
                  f"{share:>8.1f}%{k['n1']+k['n2']:>9,}")


def main():
    rows = load()
    tot = sum(r[3] for r in rows)
    print(f"{tot:,} notices with a named producer and a parsed birth year")
    report(rows, "Pooled endpoints: 2010-2012 vs 2023-2025",
           {2010, 2011, 2012}, {2023, 2024, 2025})
    report(rows, "Single-year endpoints: 2010 vs 2025 (thin; for comparison)",
           {2010}, {2025})


if __name__ == "__main__":
    main()
