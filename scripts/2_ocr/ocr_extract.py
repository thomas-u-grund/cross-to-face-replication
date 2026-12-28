#!/usr/bin/env python3
"""
OCR a Traueranzeige (death notice) image and extract structured fields:
name, birth_date, death_date, raw_text.

Heuristic, not perfect: these are printed notices with varying per-publisher
layouts, and the death-marker glyph ("†") is frequently OCR'd as garbage or
dropped entirely. Strategy:
  - run tesseract (deu) on the image
  - find all date-like tokens (numeric or German-month) in the first N lines
  - first date found = birth date, last = death date (if only one found,
    treat it as death date only)
  - name = the non-date line(s) immediately preceding the first date line
"""
import os
import re
import subprocess

# Tesseract can spawn internal OpenMP threads for some operations. Under
# many concurrent worker processes (multiprocessing.Pool) this causes severe
# CPU oversubscription -- a 17-image concurrent batch that finishes in 0.5s
# with this set to 1 can take 15s+ (and time out) without it. Each pool
# worker should be strictly single-threaded; the parallelism already comes
# from running many worker processes.
_OCR_ENV = {**os.environ, "OMP_THREAD_LIMIT": "1"}

MONTHS = (
    "Januar|Februar|M(?:ä|ae)rz|April|Mai|Juni|Juli|August|"
    "September|Oktober|November|Dezember"
)

DATE_RE = re.compile(
    rf"""
    (?:
        \d{{1,2}}\s*\.\s*\d{{1,2}}\s*\.\s*\d{{4}}          # 03.01.1935 / 19. 9.1997
        |
        \d{{1,2}}\s*\.\s*(?:{MONTHS})\s+\d{{4}}             # 6. August 1929
    )
    """,
    re.VERBOSE | re.IGNORECASE,
)

NAME_LINE_RE = re.compile(r"^[A-ZÄÖÜ][a-zäöüß\-\.']*(?:\s+[A-ZÄÖÜ][a-zäöüß\-\.']*){0,4}$")

# strip decorative OCR junk (misread crosses/flowers/quotes) from line edges,
# keeping interior letters, spaces, hyphens, periods, apostrophes
JUNK_EDGE_RE = re.compile(r"^[^A-Za-zÄÖÜäöüß]+|[^A-Za-zÄÖÜäöüß\.]+$")

NON_NAME_PHRASES = {
    "in liebe", "in stiller trauer", "statt karten", "herzlichen dank",
    "wir trauern", "in dankbarer erinnerung", "im namen der familie",
    "wir nehmen abschied", "die trauerfamilie", "gedenkportal",
}


def clean_line(l: str) -> str:
    return JUNK_EDGE_RE.sub("", l).strip()


TESSDATA_DIR = "/usr/share/tesseract-ocr/4.00/tessdata/"


def ocr_image_api(api, path: str) -> str:
    """OCR using a persistent tesserocr.PyTessBaseAPI instance (one per
    worker process, reused across many images). Much faster than spawning a
    fresh tesseract subprocess per image, since the language model is only
    loaded once per worker instead of once per image."""
    api.SetImageFile(path)
    return api.GetUTF8Text()


def ocr_image(path: str, lang: str = "deu", timeout: int = 8) -> str:
    """
    Default (automatic) page segmentation is the most accurate but, under
    concurrent load, occasional images take far longer. Bound it with a
    timeout and fall back to a fast, simpler segmentation mode (--psm 6,
    single uniform text block) that still recovers most of the text even
    if it occasionally misses a line.
    """
    try:
        result = subprocess.run(
            ["tesseract", path, "-", "-l", lang],
            capture_output=True,
            text=True,
            timeout=timeout,
            env=_OCR_ENV,
        )
        return result.stdout
    except subprocess.TimeoutExpired:
        result = subprocess.run(
            ["tesseract", path, "-", "-l", lang, "--psm", "6"],
            capture_output=True,
            text=True,
            timeout=timeout,
            env=_OCR_ENV,
        )
        return result.stdout


def extract_fields(text: str) -> dict:
    lines = [l.strip() for l in text.splitlines()]
    non_empty = [(i, l) for i, l in enumerate(lines) if l.strip()]

    # find the first line (within the top of the doc) containing a date
    date_line_idx = None
    dates_in_line = []
    for i, l in non_empty[:15]:
        found = DATE_RE.findall(l)
        if found:
            date_line_idx = i
            dates_in_line = DATE_RE.findall(l)
            break

    birth_date = None
    death_date = None
    if dates_in_line:
        dates_in_line = [d.strip() for d in dates_in_line]
        if len(dates_in_line) >= 2:
            birth_date, death_date = dates_in_line[0], dates_in_line[-1]
        else:
            death_date = dates_in_line[0]

    # if birth wasn't on the same line as death, check the line(s) just above
    if date_line_idx is not None and birth_date is None:
        for i, l in non_empty:
            if i >= date_line_idx:
                break
            m = DATE_RE.findall(l)
            if m:
                birth_date = m[0].strip()

    # name = name-shaped line(s) nearest the date line: prefer lines just
    # before it (usual layout), fall back to lines just after (memorial /
    # anniversary layouts put the date first, then a poem, then the name)
    name = None
    if date_line_idx is not None:
        window = 4
        nearby = [
            (i, clean_line(l))
            for i, l in non_empty
            if 0 < abs(i - date_line_idx) <= window and not DATE_RE.search(l)
        ]
        candidates = []
        for i, l in nearby:
            if not l or len(l) > 40:
                continue
            if l.lower() in NON_NAME_PHRASES:
                continue
            if NAME_LINE_RE.match(l):
                candidates.append((abs(i - date_line_idx), i, l))

        if candidates:
            # closest candidate to the date line; ties broken preferring the
            # line before the date (that's the more common layout)
            candidates.sort(key=lambda c: (c[0], c[1] > date_line_idx))
            best_dist, best_i, best_line = candidates[0]
            parts = [best_line]
            # pull in an adjacent name-shaped line on the same side (e.g.
            # "Herbert" / "Michehl" split across two lines)
            neighbor_i = best_i - 1 if best_i < date_line_idx else best_i + 1
            neighbor = next((l for i, l in nearby if i == neighbor_i), None)
            if neighbor:
                neighbor_clean = clean_line(neighbor)
                if NAME_LINE_RE.match(neighbor_clean) and len(neighbor_clean) <= 40:
                    if neighbor_i < best_i:
                        parts.insert(0, neighbor_clean)
                    else:
                        parts.append(neighbor_clean)
            name = " ".join(parts)

    return {
        "name": name,
        "birth_date": birth_date,
        "death_date": death_date,
        "raw_text": text,
    }


if __name__ == "__main__":
    import sys

    for fp in sys.argv[1:]:
        text = ocr_image(fp)
        fields = extract_fields(text)
        print("=" * 80)
        print(fp)
        print("name:", fields["name"])
        print("birth_date:", fields["birth_date"])
        print("death_date:", fields["death_date"])
