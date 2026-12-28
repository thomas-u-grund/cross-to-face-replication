#!/usr/bin/env python3
"""Draw the second-person coding sample (section 6.1).

Passages containing an informal second-person form, 90 per period (2010-14, 2015-19,
2020-25), by reservoir sampling over the OCR text with random.Random(20261107). The clause
around the first match is cut out and every token of the extracted name field is replaced
by [Name]; the passage is cut where a signature run or a kinship marker begins.
Writes work/coding/address_passages.json (for tools/address_coder) and
work/coding/address_manifest.csv (i, period, year), read by paper_numbers.py.
"""
import csv, glob, html, json, os, random, re, sys
from collections import defaultdict

csv.field_size_limit(sys.maxsize)
P = "."
OUT = os.path.join("work", "coding")
PER_PERIOD = 90
WINDOW = 120          # characters of context either side of the match

SECOND = re.compile(r"\bdu\b|\bdich\b|\bdir\b|\bdein(e|er|em|en|es)?\b", re.I)
WS = re.compile(r"\s+")


def period_of(y):
    return "2010-14" if y <= 2014 else "2015-19" if y <= 2019 else "2020-25"


# A signature block is a run of capitalised tokens with no lower-case verb
# between them - "Volker und Petra Mueller geb. Haase Gerda Lemke". The clause
# carrying the pronoun never needs it, so the passage is cut where one begins.
SIGRUN = re.compile(r"(?:\b[A-ZÄÖÜ][a-zäöüß]+\b[ ,]+){3,}")
KIN = re.compile(r"\b(geb|verw|geborene)\.?\b", re.I)


def passage(text, name):
    """The clause around the first match, with personal names removed."""
    m = SECOND.search(text)
    if not m:
        return None, None
    a, b = max(0, m.start() - WINDOW), min(len(text), m.end() + WINDOW)
    seg = text[a:b]
    lead = re.search(r'[.!?;]\s+', seg[:WINDOW])
    if lead:
        seg = seg[lead.end():]
    tail = list(re.finditer(r'[.!?;]', seg))
    if tail and tail[-1].end() > len(seg) // 2:
        seg = seg[:tail[-1].end()]

    for tok in re.findall(r"\w{3,}", name or ""):
        seg = re.sub(re.escape(tok), "[Name]", seg, flags=re.I)

    # cut at a signature run or a kinship marker, but never before the pronoun
    hit = SECOND.search(seg)
    if not hit:
        return None, None
    cut = len(seg)
    for rx in (SIGRUN, KIN):
        for mm in rx.finditer(seg):
            if mm.start() > hit.end():
                cut = min(cut, mm.start())
                break
    seg = seg[:cut].strip(" ,;–-")
    return seg.strip(), hit.group(0)


def main():
    os.makedirs(OUT, exist_ok=True)
    rnd = random.Random(20261107)
    pool, popn = defaultdict(list), defaultdict(int)

    for of in sorted(glob.glob(f"{P}/data/ocr/*/ocr_*.csv")):
        pub = os.path.basename(os.path.dirname(of))
        year = int(os.path.basename(of)[4:8])
        per = period_of(year)
        with open(of, newline="", encoding="utf-8", errors="replace") as fh:
            for r in csv.DictReader(fh):
                text = WS.sub(" ", r.get("raw_text") or "")
                if not SECOND.search(text):
                    continue
                popn[per] += 1
                rec = (text, r.get("name") or "", pub, year)
                if len(pool[per]) < PER_PERIOD * 15:
                    pool[per].append(rec)
                elif rnd.random() < 0.0008:
                    pool[per][rnd.randrange(len(pool[per]))] = rec
        print(f"  {pub:<32}{year}", flush=True)

    items, idx = [], 0
    for per in ("2010-14", "2015-19", "2020-25"):
        cand = pool[per][:]
        rnd.shuffle(cand)
        got = 0
        for text, name, pub, year in cand:
            if got >= PER_PERIOD:
                break
            seg, hit = passage(text, name)
            if not seg or len(seg) < 40 or "[Name]" == seg:
                continue
            items.append(dict(i=idx, period=per, year=year, seg=seg, hit=hit))
            idx += 1
            got += 1
        print(f"  sampled {got} for {per} (population {popn[per]:,})")

    order = list(range(len(items)))
    rnd.shuffle(order)
    json.dump(dict(order=order,
                   items=[{k: it[k] for k in ("i", "seg", "hit")} for it in items]),
              open(os.path.join(OUT, "address_passages.json"), "w"), ensure_ascii=False)
    with open(os.path.join(OUT, "address_manifest.csv"), "w", newline="",
              encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["i", "period", "year"])
        w.writeheader()
        for it in items:
            w.writerow({k: it[k] for k in ("i", "period", "year")})
    print(f"\n{len(items)} passages -> {OUT}")


if __name__ == "__main__":
    main()
