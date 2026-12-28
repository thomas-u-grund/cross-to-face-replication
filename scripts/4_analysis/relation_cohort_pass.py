#!/usr/bin/env python3
"""Relation x birth-cohort cells, for a Kitagawa decomposition run inside
signing groups.

The decomposition in the paper holds the DECEDENT's birth cohort fixed, which
constrains the composition of the commemorated but says nothing about the
people writing. The signer comparison holds the writers' relation to the
deceased fixed but not their cohorts. Crossing the two asks a narrower and
better question: inside notices signed only by a spouse - where the writer's
generation is pinned to the decedent's - how much of the decline is still
compositional?

Two outcomes are carried. Religious iconography is the paper's headline, but
it is selected from a supplied menu, and the publisher survey establishes that
~80% of notices are placed through funeral directors working from pattern
books. Catholic ritual vocabulary is the channel no catalogue can supply: a
notice naming a Sechswochenamt reports a Mass the family actually arranged.
If the decomposition behaves the same way on both, the result does not rest on
the supply channel.
"""
import collections, csv, glob, os, re, sys

csv.field_size_limit(sys.maxsize)
P = "."

REL = [
 ("parent",     r"\b(unser|unsere|mein|meine)\s+(?:\w+\s+){0,2}?"
                r"(sohn|tochter|s(ö|oe)hnchen|t(ö|oe)chterchen)\b"),
 ("grandchild", r"\b(unser|unsere)\s+(?:\w+\s+){0,2}?"
                r"(opa|oma|gro(ß|ss)vater|gro(ß|ss)mutter|gro(ß|ss)papa|gro(ß|ss)mama|"
                r"uropa|uroma|urgro(ß|ss)vater|urgro(ß|ss)mutter)\b"),
 ("child",      r"\b(unser|unsere|mein|meine)\s+(?:\w+\s+){0,2}?"
                r"(vater|mutter|papa|mama|vati|mutti|pappa)\b"),
 ("sibling",    r"\b(unser|unsere|mein|meine)\s+(?:\w+\s+){0,2}?"
                r"(bruder|schwester)\b"),
 ("spouse",     r"\b(mein|meine)\s+(?:\w+\s+){0,2}?"
                r"(ehemann|ehefrau|mann|frau|gatte|gattin|lebensgef(ä|ae)hrt\w*)\b"),
]
REL = [(name, re.compile(rx, re.I)) for name, rx in REL]

# the channel a pattern book cannot supply: these name a specific Mass
CATH = re.compile(r"sechswochenamt|jahrged(ä|ae)chtnis|jahresged(ä|ae)chtnis|"
                  r"seelenamt|sterbeamt|requiem|pfarrkirche|rosenkranz|totenmesse",
                  re.I)
YEAR = re.compile(r"\b(1[89]\d{2}|20[0-2]\d)\b")
WS = re.compile(r"\s+")


def group(found):
    if not found:
        return None
    if "parent" in found:
        return "parent"
    desc = bool(found & {"child", "grandchild"})
    if "spouse" in found:
        return "spouse_desc" if desc else "spouse_only"
    if desc:
        return "grandchild_only" if found == {"grandchild"} else "desc_only"
    return "sibling_only" if "sibling" in found else None


def cohort(birth_date):
    """Decedent birth decade, from the already-parsed birth_date column."""
    if not birth_date:
        return None
    m = YEAR.search(birth_date)
    if not m:
        return None
    y = int(m.group(1))
    if not (1890 <= y <= 2020):
        return None
    return (y // 10) * 10


def main():
    agg = collections.defaultdict(collections.Counter)
    seen = matched = 0
    for vf in sorted(glob.glob(f"{P}/work/vision/*/vision_*.csv")):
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
                seen += 1
                text = WS.sub(" ", r.get("raw_text") or "")
                rel = group({n for n, rx in REL if rx.search(text)})
                coh = cohort(r.get("birth_date"))
                if not rel or coh is None:
                    continue
                matched += 1
                a = agg[(pub, year, rel, coh)]
                a["n"] += 1
                a["relig"] += 1 if float(v.get("p_relig") or 0) >= 0.5 else 0
                a["cath_rit"] += 1 if CATH.search(text) else 0
                a["portrait"] += 1 if int(v.get("n_F") or 0) > 0 else 0
        print(f"  {pub:<32}{year}  matched={matched:,}", flush=True)

    out = f"{P}/work/analysis/relation_cohort_cells.csv"
    cols = ["n", "relig", "cath_rit", "portrait"]
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["publisher", "year", "relation", "cohort"] + cols)
        for k, a in sorted(agg.items()):
            w.writerow(list(k) + [a[c] for c in cols])
    print(f"\n{matched:,} of {seen:,} notices name a relation AND a birth year "
          f"({100*matched/seen:.1f}%)")
    print(f"{len(agg):,} cells -> {out}")


if __name__ == "__main__":
    main()
