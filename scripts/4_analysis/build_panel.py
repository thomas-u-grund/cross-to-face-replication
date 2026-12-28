#!/usr/bin/env python3
"""Build the publisher-year analytic panel from the image records and the OCR text.

One row per publisher-year (40 x 16 = 640 cells). Counts, not rates, so the
models can be fitted as binomial GLMs with the cell as the unit and the notice
as the trial - which is algebraically identical to notice-level logistic
regression with publisher fixed effects, and runs in a second instead of an hour.
"""
import collections, csv, glob, os, re, sys
from collections import defaultdict

csv.field_size_limit(sys.maxsize)
PROJ = "."
OUT = os.path.join(PROJ, "work", "analysis")

EAST = {"gedenken_freiepresse_de", "trauer_in_thueringen_de", "trauer_nordkurier_de",
        "harztrauer_de", "trauer38_de"}
CATH = {"volksfreund_trauer_de", "saarbruecker_zeitung_trauer_de", "trauer_ovb_online_de",
        "trauer_merkur_de", "trauer_rheinpfalz_de", "az_trauer_de", "rz_trauer_de",
        "trauer_ga_de"}
PROT = {"hamburgertrauer_de", "trauer_shz_de", "trauer_hna_de", "trauer_kreiszeitung_de",
        "www_trauer_lueneburg_de", "trauer_wlz_online_de", "trauer_hersfelder_zeitung_de",
        "trauer_werra_rundschau_de"}


# text markers (Table 3; patterns as in S12), counted over notices with non-empty text
TEXT = {
    "cath_rit": re.compile(r"sechswochenamt|jahrged(ä|ae)chtnis|seelenamt|sterbeamt|"
                           r"requiem|pfarrkirche|rosenkranz|totenmesse", re.I),
    "transcend": re.compile(r"\bgott(es|e)?\b|auferstehung|ewige[nrs]? (ruhe|leben)|"
                            r"ewigkeit|\bhimmel|heimgegangen|heimgang|erl(ö|oe)st", re.I),
    "clergy": re.compile(r"\bpfarrer|\bpastor|\bkaplan|\bdekan\b|\bpater\b|\bpriester", re.I),
    "second": re.compile(r"\bdu\b|\bdich\b|\bdir\b|\bdein(e|er|em|en|es)?\b", re.I),
}
# markers of other faiths and a Christian reference rate (Table S11), counted over all records
FAITH = {
    "islam": r"\bislam|muslim|moschee|\ballah\b|inna lillahi|ditib|\bkoran\b|\bimam\b",
    "jewish": r"(?<!nicht)(?<!nicht-)j(ü|ue)disch|synagoge(?!n(stra(ß|ss)e|str\.|weg|gasse|platz))|"
              r"\bschiwa\b|baruch dayan|zichrono|\brabbiner",
    "orthodox": r"(?<!un)orthodox",
    "other": r"buddhis|\bhindu(?!rch)|\bsikh\b|alevit",
    "christian": r"\bkreuz\b|\bkirche|pfarrer|pastor|requiem|\bamen\b|gottesdienst",
}
FAITH = {k: re.compile(v, re.I) for k, v in FAITH.items()}
WS = re.compile(r"\s+")


def region(p):
    return "East" if p in EAST else "West-Cath" if p in CATH else \
           "West-Prot" if p in PROT else "Unclassified"


def main():
    os.makedirs(OUT, exist_ok=True)
    cell = defaultdict(lambda: defaultdict(int))
    rep = defaultdict(collections.Counter)   # year -> letters-only text start of Islamic matches -> notices

    for f in glob.glob(os.path.join(PROJ, "work", "vision", "*", "vision_*.csv")):
        pub = os.path.basename(os.path.dirname(f))
        for r in csv.DictReader(open(f, newline="")):
            k = (pub, int(r["year"]))
            c = cell[k]
            c["n"] += 1
            if float(r["p_relig"] or 0) >= 0.5: c["relig"] += 1
            if r["has_graphic"] == "1": c["graphic"] += 1
            if int(r["n_F"]) > 0: c["portrait"] += 1
            if int(r["n_P"]) > 0: c["plant"] += 1
            if int(r["n_S"]) > 0: c["sky"] += 1
            if int(r["n_E"]) > 0: c["crest"] += 1

    for f in glob.glob(os.path.join(PROJ, "data", "ocr", "*", "ocr_*.csv")):
        pub = os.path.basename(os.path.dirname(f))
        yr = int(os.path.basename(f)[4:8])
        c = cell[(pub, yr)]
        for r in csv.DictReader(open(f, newline="", encoding="utf-8", errors="replace")):
            raw = r.get("raw_text") or ""
            c["ocr_n"] += 1
            tw = WS.sub(" ", raw)
            for k, rx in FAITH.items():
                if rx.search(tw):
                    c["f_" + k] += 1
                    if k == "islam":
                        rep[yr][re.sub(r"[^a-zäöüß]", "", tw.lower())[:200]] += 1
            t = raw.strip()
            if t and not t.startswith("__ERROR__"):
                c["txt_n"] += 1
                c["txt_chars"] += len(t)
                for k, rx in TEXT.items():
                    if rx.search(t):
                        c[k] += 1

    fields = ["publisher", "region", "year", "n", "relig", "graphic", "portrait",
              "plant", "sky", "crest",
              "txt_n", "txt_chars", "cath_rit", "transcend", "clergy", "second",
              "ocr_n"] + ["f_" + k for k in FAITH] + ["mean_chars"]
    rows = []
    for (pub, yr), c in sorted(cell.items()):
        if c["n"] == 0:
            continue
        row = {"publisher": pub, "region": region(pub), "year": yr}
        for k in fields[3:-1]:
            row[k] = c.get(k, 0)
        row["mean_chars"] = round(c["txt_chars"] / c["txt_n"], 1) if c["txt_n"] else ""
        rows.append(row)

    path = os.path.join(OUT, "publisher_year_panel.csv")
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader(); w.writerows(rows)

    # Table S11 note: the largest group of identical texts among each year's Islamic matches
    with open(os.path.join(OUT, "islam_repeats.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["year", "matches", "largest_identical"])
        for yr in sorted(rep):
            w.writerow([yr, sum(rep[yr].values()), max(rep[yr].values())])

    pubs = {r["publisher"] for r in rows}
    print(f"panel: {len(rows)} publisher-year cells, {len(pubs)} publishers, "
          f"{sum(r['n'] for r in rows):,} notices")
    print(f"years {min(r['year'] for r in rows)}-{max(r['year'] for r in rows)}")
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
