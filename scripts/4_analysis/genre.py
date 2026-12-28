#!/usr/bin/env python3
"""Rule-based genre classifier for German death notices.

The corpus mixes at least four genres that are NOT interchangeable:

  todesanzeige  the death announcement itself
  danksagung    the thank-you published after the funeral
  jahrgedenken  anniversary / memorial notice - and note that Jahrgedaechtnis
                and Sechswochenamt are Catholic Mass types, so the prevalence
                of this genre is itself a religiosity measure
  nachruf       an obituary placed by an employer, club or association

Rules run in priority order, most distinctive marker first. Anniversary and
thank-you notices announce themselves explicitly in German, which is why a
lexical approach is appropriate here rather than a learned classifier.
"""
import re

_WS = re.compile(r"\s+")


def _norm(t):
    """OCR text carries hard line breaks mid-phrase; multi-word patterns would
    otherwise silently fail on exactly the notices that state their genre."""
    return _WS.sub(" ", t)

RULES = [
    ("jahrgedenken", re.compile(
        r"jahrged(ä|ae)chtnis|jahresged(ä|ae)chtnis|sechswochenamt|"
        r"\bjahrestag\b|\btodestag\b|zum ged(e|ä)nken|in ged(e|ä)nken|"
        r"zur erinnerung an|ein jahr ohne|jahre ohne dich|"
        r"in stillem ged(e|ä)nken|gedenkanzeige", re.I)),

    ("danksagung", re.compile(
        r"danksagung|herzlich(en|st|sten)? dank\b|"
        r"wir danken (allen|euch|ihnen|all )|danken wir allen|"
        r"danken (wir )?(ganz )?herzlich|"
        r"\bvergelt'?s gott\b|sagen wir danke|danke sagen|"
        r"f(ü|ue)r die (vielen )?(beweise|zeichen)? ?(der )?(herzlichen )?anteilnahme|"
        r"f(ü|ue)r die erwiesene anteilnahme|tief bewegt von der|"
        r"(ü|ue)berw(ä|ae)ltigende anteilnahme|"
        r"m(ö|oe)chten wir uns( ganz)? herzlich bedanken", re.I)),

    ("nachruf", re.compile(
        r"\bnachruf\b|wir trauern um unser(en|e)? (langj(ä|ae)hrige[sn]? )?"
        r"(mitglied|mitarbeiter|kolleg|ehrenmitglied|vorstand)|"
        r"die (belegschaft|gesch(ä|ae)ftsleitung|gesch(ä|ae)ftsf(ü|ue)hrung)|"
        r"der (vorstand|aufsichtsrat)|betriebsrat|"
        r"wir werden ihm ein ehrendes andenken|ehrendes andenken bewahren", re.I)),

    ("todesanzeige", re.compile(
        r"wir trauern um|ist (von uns gegangen|verstorben|eingeschlafen)|"
        r"\bverstarb\b|\bverschieden\b|nehmen wir abschied|"
        r"nach (langer|kurzer|schwerer)( ,? schwerer)? krankheit|"
        r"die (beisetzung|trauerfeier|beerdigung|urnenbeisetzung)|"
        r"pl(ö|oe)tzlich und unerwartet|traueranzeige|"
        r"in liebe und dankbarkeit nehmen wir abschied", re.I)),
]


def classify(text):
    # An OCR failure stores its error message, which quotes the image filename
    # ("...-Traueranzeige-..."), and the death-announcement rule matched it:
    # 28 failed records were counted as death announcements.
    if not text or not text.strip() or text.lstrip().startswith("__ERROR__"):
        return "unclassified"
    text = _norm(text)
    for name, pat in RULES:
        if pat.search(text):
            return name
    return "unclassified"


def classify_all(text):
    """Every genre whose markers fire - for measuring rule overlap."""
    text = _norm(text)
    return [n for n, p in RULES if p.search(text)]
