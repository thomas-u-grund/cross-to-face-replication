#!/usr/bin/env python3
"""Do religious retreat and person-centred commemoration move together?

The corpus-level series show one falling and two rising over the same fifteen
years, which is what a single reorganisation would look like and also what two
coincident but unrelated trends would look like. Outlets separate them: each
publisher is its own fifteen-year series, so we can ask whether the outlets
where religious symbols fall fastest are also the outlets where portraits and
direct address rise fastest.

Slopes are estimated per publisher by weighted least squares on year, weights =
cell size, which is the publisher-level analogue of the pooled specification.
"""
import csv, itertools, math
from collections import defaultdict

P = "."
MEASURES = ["relig", "portrait", "second"]
MINYEARS, MINN = 8, 3000


def wls_slope(xs, ys, ws):
    sw = sum(ws)
    mx = sum(w * x for w, x in zip(ws, xs)) / sw
    my = sum(w * y for w, y in zip(ws, ys)) / sw
    num = sum(w * (x - mx) * (y - my) for w, x, y in zip(ws, xs, ys))
    den = sum(w * (x - mx) ** 2 for w, x in zip(ws, xs))
    return num / den if den else None


def pearson(a, b):
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    da = math.sqrt(sum((x - ma) ** 2 for x in a))
    db = math.sqrt(sum((y - mb) ** 2 for y in b))
    return num / (da * db) if da and db else float("nan")


def spearman(a, b):
    def rank(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
                j += 1
            avg = (i + j) / 2 + 1
            for k in range(i, j + 1):
                r[order[k]] = avg
            i = j + 1
        return r
    return pearson(rank(a), rank(b))


def fisher_ci(r, n, level=1.96):
    z = 0.5 * math.log((1 + r) / (1 - r))
    se = 1 / math.sqrt(n - 3)
    lo, hi = z - level * se, z + level * se
    return math.tanh(lo), math.tanh(hi)


def main():
    # publisher -> year -> {measure: (num, den)}
    cells = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
    with open(f"{P}/work/analysis/enriched_cells.csv", newline="") as fh:
        for r in csv.DictReader(fh):
            pub, year = r["publisher"], int(r["year"])
            n = float(r["n"])
            if not n:
                continue
            d = cells[pub][year]
            d["n"] += n
            for m in MEASURES:
                d[m] += float(r[m] or 0)

    slopes, kept = {}, []
    for pub, ys in cells.items():
        years = sorted(y for y in ys if ys[y]["n"] >= 50)
        tot = sum(ys[y]["n"] for y in years)
        if len(years) < MINYEARS or tot < MINN:
            continue
        kept.append((pub, len(years), int(tot)))
        s = {}
        for m in MEASURES:
            xs = years
            ws = [ys[y]["n"] for y in years]
            vs = [100 * ys[y][m] / ys[y]["n"] for y in years]
            s[m] = wls_slope(xs, vs, ws)
        slopes[pub] = s

    print(f"{len(slopes)} outlets with >={MINYEARS} years and >={MINN:,} notices\n")
    print(f"{'outlet':<34}{'years':>6}{'n':>10}"
          + "".join(f"{m:>12}" for m in MEASURES))
    for pub, ny, tot in sorted(kept, key=lambda t: slopes[t[0]]["relig"]):
        s = slopes[pub]
        print(f"{pub:<34}{ny:>6}{tot:>10,}"
              + "".join(f"{s[m]:>12.3f}" for m in MEASURES))

    print("\nper-year percentage-point slopes; correlations across outlets:")
    n = len(slopes)
    for a, b in itertools.combinations(MEASURES, 2):
        xa = [slopes[p][a] for p in slopes]
        xb = [slopes[p][b] for p in slopes]
        r = pearson(xa, xb)
        lo, hi = fisher_ci(r, n)
        rho = spearman(xa, xb)
        print(f"  {a:>9} vs {b:<9} r = {r:+.3f}  [{lo:+.3f}, {hi:+.3f}]"
              f"   rho = {rho:+.3f}")

    print("\nsign pattern:")
    nr = sum(1 for p in slopes if slopes[p]["relig"] < 0)
    npo = sum(1 for p in slopes if slopes[p]["portrait"] > 0)
    nse = sum(1 for p in slopes if slopes[p]["second"] > 0)
    print(f"  religious symbols fall in {nr}/{n} outlets")
    print(f"  portraits rise in        {npo}/{n}")
    print(f"  direct address rises in  {nse}/{n}")
    allthree = sum(1 for p in slopes if slopes[p]["relig"] < 0
                   and slopes[p]["portrait"] > 0 and slopes[p]["second"] > 0)
    print(f"  all three in the expected direction: {allthree}/{n}")


if __name__ == "__main__":
    main()
