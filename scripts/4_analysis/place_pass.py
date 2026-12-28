#!/usr/bin/env python3
"""Attach a municipality to every notice that names one, and join Zensus 2022.

Geography in the paper so far is the outlet's seat municipality: 40 points, one
per portal, standing in for whole circulation areas. Notices frequently name a
place themselves - in a postcode line, a cemetery, or a dateline - so the unit
can be the notice instead of the portal.

Output is one row per municipality x year x publisher cell, carrying the count
of notices and of religious icons, so the confessional analysis can be run at
notice level with cells that are still small enough to model.
"""
import collections, csv, glob, os, re, sys, unicodedata

csv.field_size_limit(sys.maxsize)
P = "."
HERE = os.path.dirname(os.path.abspath(__file__))

WEEK = r"Montag|Dienstag|Mittwoch|Donnerstag|Freitag|Samstag|Sonnabend|Sonntag"
MON = (r"Januar|Februar|März|Maerz|April|Mai|Juni|Juli|August|September|"
       r"Oktober|November|Dezember")
BAD = re.compile(r"^(%s|%s)\b" % (WEEK, MON), re.I)
TAIL = re.compile(r"\s+(statt\w*|um|am|auf|im|in|bei|und|der|die|das|zur|zum|sowie)$", re.I)
NAME = r"[A-ZÄÖÜ][A-Za-zÄÖÜäöüß\-\.]{2,}"
PLZ = re.compile(r"\b(\d{5})\s+(%s(?:[ -]%s){0,2})" % (NAME, NAME))
FRIED = re.compile(r"friedhof\s+(?:in|zu)\s+(%s(?:[ -]%s){0,2})" % (NAME, NAME), re.I)
DATED = re.compile(r"(?:^|\n|\.\s)(%s(?:[ -]%s){0,2}),\s*den\s+\d{1,2}\." % (NAME, NAME))
STOP = {"Die", "Der", "Das", "Wir", "In", "Am", "Familie", "Trauerfeier", "Beisetzung",
        "Beerdigung", "Traueranschrift", "Todesanzeige", "Danksagung", "Nachruf",
        "Unser", "Unsere", "Mein", "Meine", "Es", "Sie", "Allen", "Herr", "Frau"}

SUF = re.compile(r",\s*(Stadt|Landeshauptstadt|Hansestadt|Universitätsstadt|Kreisstadt|"
                 r"Große Kreisstadt|Markt|Flecken|kreisfreie Stadt|Bergstadt|GKSt|"
                 r"Lutherstadt|Bundesstadt|Wissenschaftsstadt|Stadt der.*)\b.*$", re.I)


def norm(s):
    s = SUF.sub("", str(s))
    s = re.sub(r"\s*\(.*?\)", "", s).replace("ß", "ss")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]+", " ", s).strip().lower()


def clean(p):
    p = p.split("\n")[0].strip(" .,-")
    prev = None
    while prev != p:
        prev = p
        p = TAIL.sub("", p).strip(" .,-")
    return p


def extract(t):
    """Return (source, postcode, place) for the first usable signal in a notice."""
    m = PLZ.search(t)
    if m:
        p = clean(m.group(2))
        if p and p.split()[0] not in STOP and not BAD.match(p):
            return "plz", m.group(1), p
    for kind, rx in (("friedhof", FRIED), ("dateline", DATED)):
        m = rx.search(t)
        if m:
            p = clean(m.group(1))
            if p and len(p) > 2 and p.split()[0] not in STOP and not BAD.match(p):
                return kind, "", p
    return None, "", ""


COVARIATES = os.path.join(HERE, "municipality_covariates.csv")
OUTLETS = os.path.join(HERE, "publisher_region.csv")
LAND = {"01": "SH", "02": "HH", "03": "NI", "04": "HB", "05": "NW", "06": "HE",
        "07": "RP", "08": "BW", "09": "BY", "10": "SL", "11": "BE", "12": "BB",
        "13": "MV", "14": "SN", "15": "ST", "16": "TH"}


def place_index():
    """Normalised municipality name -> list of AGS-8 codes, from the municipality table."""
    idx = collections.defaultdict(list)
    for r in csv.DictReader(open(COVARIATES, encoding="utf-8")):
        idx[norm(r["name"])].append(r["ags8"])
    return dict(idx)


def outlet_land():
    """Outlet -> Land, used only to break ties between same-named municipalities."""
    return {r["publisher"]: r["bundesland"] for r in csv.DictReader(open(OUTLETS)) if r.get("bundesland")}


def main():
    idx = place_index()
    VIS_ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(P, "work/vision")
    OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(P, "work/analysis/municipality_cells.csv")
    bl = outlet_land()

    cells = collections.Counter()      # (ags, publisher, year) -> [n, relig]
    agg = collections.defaultdict(lambda: [0, 0])
    stat = collections.Counter()

    for vf in sorted(glob.glob(os.path.join(VIS_ROOT, "*/vision_*.csv"))):
        pub = os.path.basename(os.path.dirname(vf))
        year = int(os.path.basename(vf)[7:11])
        of = os.path.join(P, "data/ocr", pub, "ocr_%d.csv" % year)
        if not os.path.exists(of):
            continue
        relig = {}
        with open(vf, newline="") as fh:
            for r in csv.DictReader(fh):
                try:
                    relig[r["image_filename"]] = 1 if float(r["p_relig"] or 0) >= 0.5 else 0
                except ValueError:
                    pass
        want = bl.get(pub)
        with open(of, newline="", encoding="utf-8", errors="replace") as fh:
            for r in csv.DictReader(fh):
                fn = r.get("image_filename")
                if fn not in relig:
                    continue
                stat["notices"] += 1
                kind, plz, place = extract(r.get("raw_text") or "")
                if not place:
                    stat["no_place"] += 1
                    continue
                cands = idx.get(norm(place))
                if not cands:
                    stat["no_match"] += 1
                    continue
                if len(cands) > 1:
                    if want:
                        cands = [c for c in cands if LAND.get(c[:2]) == want] or cands
                    if len(cands) > 1:
                        stat["ambiguous"] += 1
                        continue
                ags = cands[0]
                stat["matched"] += 1
                stat["via_" + kind] += 1
                a = agg[(ags, pub, year)]
                a[0] += 1
                a[1] += relig[fn]
        print("  %-30s %d  matched=%d" % (pub, year, stat["matched"]), flush=True)

    out = OUT
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["ags", "publisher", "year", "n", "n_relig"])
        for (ags, pub, year), (n, nr) in sorted(agg.items()):
            w.writerow([ags, pub, year, n, nr])

    print("\n--- extraction ---")
    tot = stat["notices"]
    for k in ("notices", "no_place", "no_match", "ambiguous", "matched",
              "via_plz", "via_friedhof", "via_dateline"):
        print("  %-14s %10s  %5.1f%%" % (k, format(stat[k], ","), 100 * stat[k] / max(1, tot)))
    print("\n  municipalities: %d" % len({a for a, _, _ in agg}))
    print("  cells written : %d -> %s" % (len(agg), out))


if __name__ == "__main__":
    main()
