#!/usr/bin/env python3
"""Cell file for Table S8 rows 2-10 and the producer-named comparison of section 6.2.

Cells: outlet x year x genre (genre.classify) x birth5 (5-year bin of the birth year,
1890-2020, from the parsed birth_date column) x has_producer (the notice names a producer
group, as in relation_pass.py) x died_this_year (year of death = publication year).
Counts: n, relig (p_relig >= 0.5), cath_rit, portrait (n_F > 0), age_n, age_sum.

    python3 robust_pass.py VISION_DIR OUT_CSV
"""
import collections, csv, glob, os, re, sys

csv.field_size_limit(sys.maxsize)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from genre import classify
from relation_cohort_pass import REL, CATH, group

P = "."
YEAR = re.compile(r"\b(1[89]\d{2}|20[0-2]\d)\b")
WS = re.compile(r"\s+")


def year_of(s):
    m = YEAR.search(s or "")
    return int(m.group(1)) if m else None


def main(vdir, out):
    agg = collections.defaultdict(collections.Counter)
    ages = collections.Counter()        # (publisher, age at death) -> notices
    for vf in sorted(glob.glob(f"{vdir}/*/vision_*.csv")):
        pub = os.path.basename(os.path.dirname(vf))
        year = int(os.path.basename(vf)[7:11])
        of = f"{P}/data/ocr/{pub}/ocr_{year}.csv"
        if not os.path.exists(of):
            continue
        with open(vf, newline="") as fh:
            vis = {r["image_filename"]: r for r in csv.DictReader(fh)}
        with open(of, newline="", encoding="utf-8", errors="replace") as fh:
            for r in csv.DictReader(fh):
                v = vis.get(r.get("image_filename"))
                if not v:
                    continue
                by = year_of(r.get("birth_date"))
                if by is None or not (1890 <= by <= 2020):
                    continue
                raw = r.get("raw_text") or ""
                text = WS.sub(" ", raw)
                dy = year_of(r.get("death_date"))
                k = (pub, year, classify(raw), by // 5 * 5,
                     int(group({n for n, rx in REL if rx.search(text)}) is not None),
                     int(dy == year))
                a = agg[k]
                a["n"] += 1
                a["relig"] += float(v.get("p_relig") or 0) >= 0.5
                a["cath_rit"] += bool(CATH.search(text))
                a["portrait"] += int(v.get("n_F") or 0) > 0
                if dy is not None and dy >= by:
                    a["age_n"] += 1
                    a["age_sum"] += dy - by
                    ages[(pub, dy - by)] += 1
        print(f"  {pub:<32}{year}", flush=True)
    cols = ["n", "relig", "cath_rit", "portrait", "age_n", "age_sum"]
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["publisher", "year", "genre", "birth5", "has_producer", "died_this_year"] + cols)
        for k, a in sorted(agg.items()):
            w.writerow(list(k) + [int(a[c]) for c in cols])
    with open(os.path.join(os.path.dirname(out), "age_at_death.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["publisher", "age", "n"])
        for (pub, age), n in sorted(ages.items()):
            w.writerow([pub, age, n])
    print("wrote", out, sum(a["n"] for a in agg.values()), "notices")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
