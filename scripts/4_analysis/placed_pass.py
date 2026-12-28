#!/usr/bin/env python3
"""One row per placed notice: municipality, outlet and Christian-symbol flag (S13 terciles).

A notice is placed by the rules of place_pass.py (postcode line, cemetery or dateline,
matched to a municipality name; ties between same-named municipalities are broken by the
outlet's Land, otherwise the notice is left unplaced). The flag is n_C > 0.
Writes work/analysis/placed_notices.csv.
"""
import csv, glob, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from place_pass import extract, norm, place_index, outlet_land, LAND

csv.field_size_limit(sys.maxsize)
P = "."
OUT = f"{P}/work/analysis/placed_notices.csv"


def main():
    idx = place_index()
    bl = outlet_land()
    seen = 0
    with open(OUT, "w", newline="", encoding="utf-8") as fh_out:
        w_out = csv.writer(fh_out)
        w_out.writerow(["ags", "publisher", "sym_C"])
        for vf in sorted(glob.glob(f"{P}/work/vision/*/vision_*.csv")):
            pub = os.path.basename(os.path.dirname(vf))
            year = int(os.path.basename(vf)[7:11])
            of = f"{P}/data/ocr/{pub}/ocr_{year}.csv"
            if not os.path.exists(of):
                continue
            with open(vf, newline="") as fh:
                vis = {r["image_filename"]: r for r in csv.DictReader(fh)}
            want = bl.get(pub)
            rows = []
            with open(of, newline="", encoding="utf-8", errors="replace") as fh:
                for r in csv.DictReader(fh):
                    v = vis.get(r.get("image_filename"))
                    if not v:
                        continue
                    kind, plz, place = extract(r.get("raw_text") or "")
                    if not place:
                        continue
                    cands = idx.get(norm(place))
                    if not cands:
                        continue
                    if len(cands) > 1:
                        if want:
                            cands = [c for c in cands if LAND.get(c[:2]) == want] or cands
                        if len(cands) > 1:
                            continue
                    seen += 1
                    rows.append([cands[0], pub, 1 if int(v.get("n_C") or 0) > 0 else 0])
            w_out.writerows(rows)
    print(f"{seen:,} placed notices -> {OUT}")


if __name__ == "__main__":
    main()
