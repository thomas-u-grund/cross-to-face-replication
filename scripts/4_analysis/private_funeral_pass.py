#!/usr/bin/env python3
"""How often does a notice announce a funeral held privately?

Section 6.5 argues that the form of the genre held steady while its content
changed. The sharpest test of that is an external shock: in 2020 and 2021
German funerals were subject to gathering limits, and a notice says whether
the funeral was public. If the form absorbed that and recovered while what the
notice announced moved sharply, form stability is a property of the genre
rather than an absence of events to react to.

Run over every notice in the balanced panel of outlets observed in all sixteen
years, so entry and exit cannot produce the trend.
"""
import collections, csv, glob, os, re, sys

csv.field_size_limit(sys.maxsize)
P = "."
PRIV = re.compile(r"in aller stille|engsten familienkreis|im engsten kreis|"
                  r"stille beisetzung|stiller trauerfeier", re.I)
WS = re.compile(r"\s+")


def main():
    files = sorted(glob.glob(f"{P}/data/ocr/*/ocr_*.csv"))
    # The same balanced panel the paper uses elsewhere: outlets reaching the
    # 100-notice estimation threshold in every year of the window.
    vol = collections.defaultdict(int)
    for r in csv.DictReader(open(f"{P}/work/analysis/publisher_year_panel.csv")):
        vol[(r["publisher"], int(r["year"]))] += int(r["n"])
    years = sorted({y for _, y in vol})
    bal = sorted(p for p in {q for q, _ in vol}
                 if all(vol.get((p, y), 0) >= 100 for y in years))
    print(f"balanced panel: {len(bal)} outlets, {years[0]}-{years[-1]}", flush=True)

    cell = collections.defaultdict(collections.Counter)
    for f in files:
        pub = os.path.basename(os.path.dirname(f))
        if pub not in bal:
            continue
        y = int(os.path.basename(f)[4:8])
        c = cell[y]
        with open(f, newline="", encoding="utf-8", errors="replace") as fh:
            for r in csv.DictReader(fh):
                c["n"] += 1
                if PRIV.search(WS.sub(" ", r.get("raw_text") or "")):
                    c["priv"] += 1
        print(f"  {pub:<32}{y}  n={c['n']:,}", flush=True)

    out = f"{P}/work/analysis/private_funeral_by_year.csv"
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["year", "n", "private", "pct"])
        for y in years:
            c = cell[y]
            w.writerow([y, c["n"], c["priv"], round(100 * c["priv"] / c["n"], 2)])
    print(f"\nyear   notices    private")
    for y in years:
        c = cell[y]
        print(f"{y}  {c['n']:>8,}  {c['priv']/c['n']:>8.2%}")
    print(f"-> {out}")


if __name__ == "__main__":
    main()
