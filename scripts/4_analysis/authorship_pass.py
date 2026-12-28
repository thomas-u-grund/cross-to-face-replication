#!/usr/bin/env python3
"""Who composed the notice? And how much of the aggregate decline is within-cohort?

Two additions the review demands.

1. AUTHORSHIP. The decedent's birth cohort is not the cultural actor's cohort:
   a notice is written by whoever survived. German notices betray the author's
   relation to the deceased in two places - the salutation ("mein lieber
   Ehemann" = a widow writing; "unsere liebe Mutter" = children writing) and the
   signature ("Deine Ehefrau Helga"; "Deine Kinder mit Familien"). Splitting on
   this lets us ask whether the decline also occurs where the author belongs to
   the decedent's OWN generation - a surviving spouse - rather than to a
   younger one.

2. DECOMPOSITION. A Kitagawa decomposition of the aggregate 2010->2025 change
   into a part due to the shifting cohort composition of deaths and a part due
   to change within cohort strata. This is a decomposition claim, not an APC
   identification claim, and it is what the design actually supports.
"""
import csv, glob, os, re, sys, time
from collections import Counter, defaultdict

csv.field_size_limit(sys.maxsize)
P = "."
OUT = os.path.join(P, "work", "analysis")
YR = re.compile(r"(18[5-9]\d|19\d\d|20[0-2]\d)")
_WS = re.compile(r"\s+")

# the surviving spouse: addressed as husband/wife, or signing as one
SPOUSE = re.compile(
    r"\b(mein|meine)\s+(lieber|liebe|geliebter|geliebte|herzensguter)?\s*"
    r"(ehemann|ehefrau|mann|frau|gatte|gattin|lebensgef(ä|ae)hrt)"
    r"|\b(dein|deine|ihr|ihre|sein|seine)\s+(ehefrau|ehemann|gattin|gatte)\b"
    r"|\behefrau\b|\behemann\b|\bwitwe\b|\bwitwer\b", re.I)

# children or grandchildren: the deceased addressed as parent/grandparent,
# or descendants signing
DESCENDANT = re.compile(
    r"\b(unser|unsere)\s+(lieber|liebe|geliebter|geliebte|herzensguter)?\s*"
    r"(vater|mutter|papa|mama|vati|mutti|opa|oma|gro(ß|ss)vater|gro(ß|ss)mutter|uroma|uropa)"
    r"|\b(deine|dein)\s+(kinder|tochter|sohn|s(ö|oe)hne|t(ö|oe)chter)\b"
    r"|\bkinder und enkelkinder\b|\benkelkinder\b|\benkel\b|\burenkel\b", re.I)

LEX_TR = re.compile(r"\bgott(es|e)?\b|auferstehung|ewige[nrs]? (ruhe|leben)|"
                    r"ewigkeit|\bhimmel|heimgegangen|erl(ö|oe)st", re.I)


def cohort_of(by):
    if by is None:
        return "unknown"
    if by < 1920:
        return "pre1920"
    if by >= 1960:
        return "1960plus"
    return f"{by//10*10}s"


def main():
    cells = defaultdict(Counter)
    t0 = time.time()
    files = sorted(glob.glob(os.path.join(P, "data", "ocr", "*", "ocr_*.csv")))
    for fi, fp in enumerate(files, 1):
        pub = os.path.basename(os.path.dirname(fp))
        yr = int(os.path.basename(fp)[4:8])
        vis = {}
        vf = os.path.join(P, "work", "vision", pub, f"vision_{yr}.csv")
        if os.path.exists(vf):
            for r in csv.DictReader(open(vf, newline="")):
                vis[r["image_filename"]] = float(r["p_relig"] or 0) >= 0.5
        for r in csv.DictReader(open(fp, newline="", encoding="utf-8", errors="replace")):
            t = (r.get("raw_text") or "").strip()
            if not t or t.startswith("__ERROR__"):
                continue
            tn = _WS.sub(" ", t)
            sp = bool(SPOUSE.search(tn))
            de = bool(DESCENDANT.search(tn))
            author = ("spouse+desc" if (sp and de) else "spouse" if sp
                      else "descendant" if de else "none")
            b = YR.search(r.get("birth_date") or "")
            d = YR.search(r.get("death_date") or "")
            by, dy = (int(b.group()) if b else None), (int(d.group()) if d else None)
            if by and dy and not (1890 <= by <= 2015 and 2005 <= dy <= 2026
                                  and 0 <= dy - by <= 112):
                by = dy = None
            c = cells[(pub, yr, cohort_of(by), author)]
            c["n"] += 1
            if by and dy:
                c["age_n"] += 1
                c["age_sum"] += dy - by
            if LEX_TR.search(t):
                c["transcend"] += 1
            v = vis.get(r.get("image_filename", ""))
            if v is not None:
                c["vis_n"] += 1
                if v:
                    c["relig"] += 1
        if fi % 80 == 0:
            print(f"  {fi}/{len(files)}  {time.time()-t0:.0f}s", flush=True)

    F = ["publisher", "year", "cohort", "author", "n", "vis_n", "relig",
         "transcend", "age_n", "age_sum"]
    path = os.path.join(OUT, "authorship_cells.csv")
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(F)
        for (pub, yr, coh, au), c in sorted(cells.items()):
            w.writerow([pub, yr, coh, au] + [c[k] for k in F[4:]])
    print(f"{len(cells):,} cells, {sum(c['n'] for c in cells.values()):,} notices, "
          f"{(time.time()-t0)/60:.1f} min -> {path}")


if __name__ == "__main__":
    main()
