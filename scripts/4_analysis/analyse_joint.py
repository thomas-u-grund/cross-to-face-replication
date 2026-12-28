#!/usr/bin/env python3
"""The joint distribution of religious symbol and portrait inside the notice."""
import csv
from collections import defaultdict

P = "."
CFG = ["none", "relig_only", "port_only", "both"]
FAMILY = {"todesanzeige", "danksagung", "jahrgedenken", "unclassified"}


def load():
    rows = []
    with open(f"{P}/work/analysis/joint_cells.csv", newline="") as fh:
        for r in csv.DictReader(fh):
            r = {k: (int(v) if k not in ("publisher", "genre") else v)
                 for k, v in r.items()}
            rows.append(r)
    return rows


def tab(rows, keyf, cols, label):
    agg = defaultdict(lambda: defaultdict(int))
    for r in rows:
        k = keyf(r)
        if k is None:
            continue
        for c in cols + ["n"]:
            agg[k][c] += r[c]
    print(f"\n{label}")
    print(f"{'':<16}{'n':>10}" + "".join(f"{c:>14}" for c in cols))
    for k in sorted(agg):
        a = agg[k]
        print(f"{str(k):<16}{a['n']:>10,}"
              + "".join(f"{100*a[c]/a['n']:>13.1f}%" for c in cols))
    return agg


def main():
    rows = load()
    yr = tab(rows, lambda r: r["year"], CFG + ["graphic", "relig", "port"],
             "Image configuration, all genres, by year")

    print("\nComposition WITHIN notices that carry any graphic (row % of graphic):")
    agg = defaultdict(lambda: defaultdict(int))
    for r in rows:
        for c in ["graphic", "g_relig", "g_port", "g_other"]:
            agg[r["year"]][c] += r[c]
    print(f"{'year':<16}{'graphic n':>12}{'religious':>12}{'portrait':>12}{'neither':>12}")
    for y in sorted(agg):
        a = agg[y]
        g = a["graphic"]
        print(f"{y:<16}{g:>12,}" + "".join(
            f"{100*a[c]/g:>11.1f}%" for c in ["g_relig", "g_port", "g_other"]))

    print("\nPortrait rate inside and outside the religious half:")
    print(f"{'year':<8}{'P|relig':>12}{'P|no relig':>12}{'ratio':>10}"
          f"{'relig share':>14}")
    for y in sorted(yr):
        a = yr[y]
        rel = a["relig_only"] + a["both"]
        nor = a["none"] + a["port_only"]
        p_r = a["both"] / rel if rel else 0
        p_n = a["port_only"] / nor if nor else 0
        print(f"{y:<8}{100*p_r:>11.1f}%{100*p_n:>11.1f}%"
              f"{(p_r/p_n if p_n else float('nan')):>10.2f}"
              f"{100*rel/a['n']:>13.1f}%")

    fam = [r for r in rows if r["genre"] in FAMILY]
    tab(fam, lambda r: r["year"], CFG + ["graphic"],
        "Family-authored genres only (Nachrufe excluded), by year")

    tab(rows, lambda r: r["genre"] if r["year"] in (2010, 2025) else None,
        CFG + ["graphic"], "By genre, pooled 2010+2025 (sanity check)")

    # outlet-level: does the 'both' cell behave like substitution everywhere?
    pub = defaultdict(lambda: defaultdict(int))
    for r in rows:
        if r["year"] in (2010, 2011, 2012):
            pub[r["publisher"], "early"]
        key = (r["publisher"], "early" if r["year"] <= 2012
               else "late" if r["year"] >= 2023 else None)
        if key[1] is None:
            continue
        for c in CFG + ["graphic", "n"]:
            pub[key][c] += r[c]
    print("\nOutlet-level, first three vs last three years (>=2,000 notices each):")
    print(f"{'outlet':<34}" + "".join(f"{c:>13}" for c in CFG) + f"{'graphic':>13}")
    nsub = ntot = 0
    for p in sorted({k[0] for k in pub}):
        e, l = pub.get((p, "early")), pub.get((p, "late"))
        if not e or not l or e["n"] < 2000 or l["n"] < 2000:
            continue
        ntot += 1
        d = {c: 100 * (l[c] / l["n"] - e[c] / e["n"]) for c in CFG + ["graphic"]}
        if d["relig_only"] < 0 and d["port_only"] > 0:
            nsub += 1
        print(f"{p:<34}" + "".join(f"{d[c]:>+12.1f}" for c in CFG)
              + f"{d['graphic']:>+12.1f}")
    print(f"\nrelig-only down and port-only up in {nsub}/{ntot} outlets")


if __name__ == "__main__":
    main()
