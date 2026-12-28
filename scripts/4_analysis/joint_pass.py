#!/usr/bin/env python3
"""Do the cross and the face occupy the same slot?

The trend series are marginal: religious symbols fall, portraits rise. That is
consistent with substitution inside the notice, and equally consistent with two
unrelated movements that happen to run in opposite directions. The two differ in
the JOINT distribution, so this pass counts the four image configurations a
notice can be in - neither, religious only, portrait only, both - per publisher,
year and genre, together with the conditional composition of notices that carry
any graphic at all.

If the graphic slot is stable and its occupant changes, the share of notices
with any graphic should hold while the composition inside that share rotates
from cross to face. If photographic commemoration is simply expanding, portraits
should grow in both the religious and the non-religious half of the corpus and
the "any graphic" share should rise with them.
"""
import collections, csv, glob, os, re, sys

csv.field_size_limit(sys.maxsize)
P = "."
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from genre import classify

SECOND = re.compile(r"\bdu\b|\bdich\b|\bdir\b|\bdein(e|er|em|en|es)?\b", re.I)
WS = re.compile(r"\s+")

COLS = ["n", "none", "relig_only", "port_only", "both", "graphic",
        "g_relig", "g_port", "g_other", "relig", "port", "second",
        "second_relig", "second_norelig"]


def main():
    agg = collections.defaultdict(collections.Counter)
    seen = 0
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
                g = classify(text)
                a = agg[(pub, year, g)]
                rel = float(v.get("p_relig") or 0) >= 0.5
                por = int(v.get("n_F") or 0) > 0        # F = face/portrait
                gra = int(v.get("has_graphic") or 0) == 1
                sec = bool(SECOND.search(text))
                a["n"] += 1
                a["relig"] += rel
                a["port"] += por
                a["second"] += sec
                a["second_relig"] += sec and rel
                a["second_norelig"] += sec and not rel
                if rel and por:
                    a["both"] += 1
                elif rel:
                    a["relig_only"] += 1
                elif por:
                    a["port_only"] += 1
                else:
                    a["none"] += 1
                if gra:
                    a["graphic"] += 1
                    a["g_relig"] += rel
                    a["g_port"] += por
                    a["g_other"] += not (rel or por)
        print(f"  {pub:<32}{year}  seen={seen:,}", flush=True)

    out = f"{P}/work/analysis/joint_cells.csv"
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["publisher", "year", "genre"] + COLS)
        for (pub, year, g), a in sorted(agg.items()):
            w.writerow([pub, year, g] + [a[c] for c in COLS])
    print(f"\n{seen:,} notices, {len(agg):,} cells -> {out}")


if __name__ == "__main__":
    main()
