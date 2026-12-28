#!/usr/bin/env python3
"""Who wrote the notice, by generational distance from the deceased.

German notices open by naming what the deceased was to the writer - "unser
lieber Vater", "mein lieber Mann", "unser lieber Opa" - and they lead with the
closest relation before listing the rest. Taking the FIRST relation term found
therefore recovers the primary author's position, which orders authors by
generation relative to the decedent:

    parent (+1) - spouse/sibling (0) - child (-1) - grandchild (-2)

That ordering is what makes this a test of the cohort-replacement mechanism:
if the decline were carried by younger people writing the notices, it should be
steepest among grandchildren and shallowest among spouses.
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
SECOND = re.compile(r"\bdu\b|\bdich\b|\bdir\b|\bdein(e|er|em|en|es)?\b", re.I)
TRANS = re.compile(r"\bgott(es|e)?\b|auferstehung|ewige[nrs]? (ruhe|leben)|"
                   r"ewigkeit|\bhimmel|heimgegangen|erl(ö|oe)st", re.I)
WS = re.compile(r"\s+")


def relations(text):
    """Every relation the notice names. Notices are routinely co-signed -
    "Mein lieber Mann, unser guter Vater" is a widow and her children - so a
    single closest-relation label would hide about a third of the structure."""
    return {name for name, rx in REL if rx.search(text)}


def group(found):
    """Collapse the relation set to who, generationally, is signing.

    The cohort question is whether the deceased's own generation is present
    among the writers, so the grouping turns on that rather than on kinship
    label alone. Parents are kept apart because burying a child is a different
    event, not a different vantage point on the same one.
    """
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
                rel = group(relations(text))
                if not rel:
                    continue
                matched += 1
                a = agg[(pub, year, rel)]
                a["n"] += 1
                a["relig"] += 1 if float(v.get("p_relig") or 0) >= 0.5 else 0
                a["portrait"] += 1 if int(v.get("n_F") or 0) > 0 else 0   # F = face/portrait, P = plant
                a["graphic"] += int(v.get("has_graphic") or 0)
                a["plant"] += 1 if int(v.get("n_P") or 0) > 0 else 0
                a["second"] += 1 if SECOND.search(text) else 0
                a["transcend"] += 1 if TRANS.search(text) else 0
                a["chars"] += len(text)
        print(f"  {pub:<32}{year}  matched={matched:,}", flush=True)

    out = f"{P}/work/analysis/relation_cells.csv"
    cols = ["n", "relig", "portrait", "plant", "graphic", "second", "transcend", "chars"]
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["publisher", "year", "relation"] + cols)
        for (pub, year, rel), a in sorted(agg.items()):
            w.writerow([pub, year, rel] + [a[c] for c in cols])
    print(f"\n{matched:,} of {seen:,} notices name a relation ({100*matched/seen:.1f}%)")
    print(f"{len(agg):,} cells -> {out}")


if __name__ == "__main__":
    main()
