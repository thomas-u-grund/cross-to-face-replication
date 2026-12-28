#!/usr/bin/env python3
"""Enrichment pass: birth cohort, gender, and individualization, joined to the
vision output, aggregated to publisher x year x gender x cohort cells.

Individualization is measured as the inverse of BOILERPLATE SHARE: for each
publisher-year, the word 3-grams occurring in more than 1% of that cell's
notices are treated as that outlet's house formula for that year. A notice's
boilerplate share is the fraction of its 3-grams drawn from that formula. The
reference set is rebuilt per publisher-year, so the measure is immune to
outlets differing in template, and to templates drifting over time - it asks
only how far THIS notice departs from what its neighbours were writing.
"""
import csv, glob, os, re, sys, time
from collections import Counter, defaultdict
import gender_guesser.detector as gd

csv.field_size_limit(sys.maxsize)
PROJ = "."
OCR = os.path.join(PROJ, "data", "ocr")
VIS = os.path.join(PROJ, "work", "vision")
OUT = os.path.join(PROJ, "work", "analysis")

DET = gd.Detector(case_sensitive=False)
YR = re.compile(r"(18[5-9]\d|19\d\d|20[0-2]\d)")
STOP = {"danke", "danksagung", "nachruf", "trauer", "familie", "herr", "frau",
        "wir", "die", "der", "das", "unser", "statt", "in", "im", "und"}
_norm = re.compile(r"[^a-zäöüß0-9 ]+")
_ws = re.compile(r"\s+")

LEX = {
    "transcend": re.compile(r"\bgott(es|e)?\b|auferstehung|ewige[nrs]? (ruhe|leben)|"
                            r"ewigkeit|\bhimmel|heimgegangen|heimgang|erl(ö|oe)st", re.I),
    "cath_rit": re.compile(r"sechswochenamt|jahrged(ä|ae)chtnis|seelenamt|sterbeamt|"
                           r"requiem|pfarrkirche|rosenkranz|totenmesse", re.I),
    "second": re.compile(r"\bdu\b|\bdich\b|\bdir\b|\bdein(e|er|em|en|es)?\b", re.I),
}


def first_token(name):
    for tok in name.replace(",", " ").split():
        t = tok.strip(".").lower()
        if len(t) > 2 and t.isalpha() and t not in STOP:
            return tok.strip(".")
    return None


def gender_of(name):
    tok = first_token(name) if name else None
    if not tok:
        return "unknown"
    g = DET.get_gender(tok, "germany")
    if g in ("male", "mostly_male"):
        return "male"
    if g in ("female", "mostly_female"):
        return "female"
    return "unknown"


def cohort_of(by):
    if by is None:
        return "unknown"
    if by < 1920:
        return "pre1920"
    if by >= 1960:
        return "1960plus"
    return f"{by//10*10}s"


def main():
    os.makedirs(OUT, exist_ok=True)
    cells = defaultdict(Counter)
    t0 = time.time()
    files = sorted(glob.glob(os.path.join(OCR, "*", "ocr_*.csv")))

    for fi, fp in enumerate(files, 1):
        pub = os.path.basename(os.path.dirname(fp))
        yr = int(os.path.basename(fp)[4:8])

        vis = {}
        vf = os.path.join(VIS, pub, f"vision_{yr}.csv")
        if os.path.exists(vf):
            for r in csv.DictReader(open(vf, newline="")):
                vis[r["image_filename"]] = (float(r["p_relig"] or 0) >= 0.5,
                                            int(r["n_F"]) > 0)

        recs = []
        for r in csv.DictReader(open(fp, newline="", encoding="utf-8", errors="replace")):
            t = (r.get("raw_text") or "").strip()
            if not t or t.startswith("__ERROR__"):
                continue
            norm = _ws.sub(" ", _norm.sub(" ", t.lower())).strip()
            words = norm.split()
            if len(words) < 3:
                continue
            grams = {" ".join(words[i:i+3]) for i in range(len(words) - 2)}
            b = YR.search(r.get("birth_date") or "")
            d = YR.search(r.get("death_date") or "")
            by = int(b.group()) if b else None
            dy = int(d.group()) if d else None
            if by and dy and not (1890 <= by <= 2015 and 2005 <= dy <= 2026
                                  and 0 <= dy - by <= 112):
                by = dy = None
            recs.append((r.get("image_filename", ""), t, words, grams, by, dy,
                         gender_of(r.get("name") or "")))

        if not recs:
            continue
        # house formula for this publisher-year
        df = Counter()
        for _, _, _, grams, _, _, _ in recs:
            df.update(grams)
        thresh = max(2, int(0.01 * len(recs)))
        common = {g for g, c in df.items() if c >= thresh}

        for fn, t, words, grams, by, dy, gsex in recs:
            boiler = (len(grams & common) / len(grams)) if grams else 0.0
            coh = cohort_of(by)
            k = (pub, yr, gsex, coh)
            c = cells[k]
            c["n"] += 1
            c["chars"] += len(t)
            c["words"] += len(words)
            c["uniq"] += len(set(words))
            c["boiler_sum"] += boiler
            if by and dy:
                c["age_n"] += 1
                c["age_sum"] += dy - by
            for lk, pat in LEX.items():
                if pat.search(t):
                    c[lk] += 1
            v = vis.get(fn)
            if v is not None:
                c["vis_n"] += 1
                if v[0]:
                    c["relig"] += 1
                if v[1]:
                    c["portrait"] += 1
        if fi % 60 == 0:
            print(f"  {fi}/{len(files)} files  {time.time()-t0:.0f}s  "
                  f"{len(cells):,} cells", flush=True)

    fields = ["publisher", "year", "gender", "cohort", "n", "vis_n", "relig", "portrait",
              "transcend", "cath_rit", "second", "chars", "words", "uniq",
              "boiler_sum", "age_n", "age_sum"]
    path = os.path.join(OUT, "enriched_cells.csv")
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(fields)
        for (pub, yr, g, coh), c in sorted(cells.items()):
            w.writerow([pub, yr, g, coh] + [c[k] for k in fields[4:]])
    tot = sum(c["n"] for c in cells.values())
    print(f"\n{len(cells):,} cells, {tot:,} notices, {(time.time()-t0)/60:.1f} min")
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
