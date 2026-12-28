#!/usr/bin/env python3
"""The cohort decomposition with outlet composition held fixed.

The pooled decomposition compares 2010 with 2025 across whatever outlets were
observed in each year. Outlets enter and leave the corpus, and they differ
sharply in how religious their notices are, so a changing mix of outlets inside
a birth stratum is counted as change within that stratum. The headline figure
could in principle be partly an artefact of who was being observed.

This reruns it two ways. First on the balanced panel of outlets observed in
every year of the window, which removes entry and exit. Second on the same
panel with each outlet rescaled so that its share of notices is identical in
every year, which removes drift in the relative size of outlets as well. If
the within-stratum share survives both, the decomposition is about notices and
not about the corpus.
"""
import collections, csv, sys

P = "."
STRATA = ["pre1920", "1920s", "1930s", "1940s", "1950s", "1960plus"]
Y0, Y1 = 2010, 2025


def kitagawa(w1, r1, w2, r2):
    """Symmetric decomposition over strata populated at both endpoints."""
    common = [c for c in STRATA if w1.get(c) and w2.get(c)
              and r1.get(c) is not None and r2.get(c) is not None]
    s1 = sum(w1[c] for c in common)
    s2 = sum(w2[c] for c in common)
    comp = sum((w2[c] / s2 - w1[c] / s1) * (r1[c] + r2[c]) / 2 for c in common)
    with_ = sum((r2[c] - r1[c]) * (w1[c] / s1 + w2[c] / s2) / 2 for c in common)
    return comp, with_, common


def run(rows, outcome, denom, label, scale=None):
    num = collections.defaultdict(float)
    den = collections.defaultdict(float)
    for r in rows:
        y, c = int(r["year"]), r["cohort"]
        if c not in STRATA:
            continue
        f = scale.get((r["publisher"], y), 1.0) if scale else 1.0
        den[(y, c)] += float(r[denom]) * f
        num[(y, c)] += float(r[outcome]) * f
    w = {}
    r_ = {}
    for y in (Y0, Y1):
        w[y] = {c: den[(y, c)] for c in STRATA if den[(y, c)] > 0}
        r_[y] = {c: num[(y, c)] / den[(y, c)] for c in STRATA if den[(y, c)] > 0}
    comp, with_, common = kitagawa(w[Y0], r_[Y0], w[Y1], r_[Y1])
    tot = comp + with_
    lv0 = sum(num[(Y0, c)] for c in common) / sum(den[(Y0, c)] for c in common)
    lv1 = sum(num[(Y1, c)] for c in common) / sum(den[(Y1, c)] for c in common)
    print(f"  {label:<44}{lv0:>7.1%}{lv1:>8.1%}{100*tot:>9.2f}"
          f"{100*comp:>10.2f}{100*with_:>9.2f}{with_/tot:>9.1%}")
    return with_ / tot


def main():
    rows = [r for r in csv.DictReader(open(f"{P}/work/analysis/enriched_cells.csv"))]
    vol = collections.defaultdict(float)
    for r in rows:
        vol[(r["publisher"], int(r["year"]))] += float(r["n"])
    years = sorted({y for _, y in vol})
    pubs = sorted({p for p, _ in vol})
    bal = {p for p in pubs if all(vol.get((p, y), 0) >= 100 for y in years)}
    print(f"{len(pubs)} outlets, balanced panel {len(bal)}, {years[0]}-{years[-1]}")

    # rescale so each panel outlet carries the same weight in every year
    scale = {}
    for p in bal:
        mean = sum(vol[(p, y)] for y in years) / len(years)
        for y in years:
            scale[(p, y)] = mean / vol[(p, y)] if vol[(p, y)] else 0.0

    balrows = [r for r in rows if r["publisher"] in bal]
    for outcome, denom, name in (("relig", "vis_n", "religious iconography"),
                                 ("cath_rit", "n", "Catholic ritual vocabulary")):
        print(f"\n{name}")
        print(f"  {'specification':<44}{'2010':>7}{'2025':>8}{'total':>9}"
              f"{'composit.':>10}{'within':>9}{'within %':>9}")
        run(rows, outcome, denom, "all outlets (as reported)")
        run(balrows, outcome, denom, "balanced panel, 17 outlets")
        run(balrows, outcome, denom, "balanced panel, outlet weights fixed", scale)


if __name__ == "__main__":
    main()
