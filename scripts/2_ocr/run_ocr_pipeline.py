#!/usr/bin/env python3
"""
Full-corpus OCR pipeline: OCR every downloaded Traueranzeige image and
extract structured fields (name, birth_date, death_date) + raw text.

Resumable: for each (publisher, year) output CSV, already-written image
filenames are skipped on restart. Safe to Ctrl-C and rerun.

Output: data/ocr/<publisher>/ocr_<year>.csv
Log:    data/logs/ocr_pipeline_run.log
"""
import csv
import glob
import os
import sys
import time
import traceback

# Must be set before tesserocr/tesseract's native lib initializes, and
# before worker processes fork -- prevents OpenMP thread oversubscription
# when 20 worker processes each run tesseract concurrently. Without this,
# effective throughput drops by ~40-70% and individual images can take
# 20-30s+ instead of well under 1s.
os.environ["OMP_THREAD_LIMIT"] = "1"

from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(__file__))
from ocr_extract import ocr_image_api, extract_fields, TESSDATA_DIR

BASE = "."
IMAGES = f"{BASE}/data/images"
OUT_DIR = f"{BASE}/data/ocr"

FIELDNAMES = ["publisher", "year", "image_filename", "name", "birth_date", "death_date", "raw_text"]

_api = None


def init_worker():
    global _api
    import tesserocr
    _api = tesserocr.PyTessBaseAPI(path=TESSDATA_DIR, lang="deu")


def worker(task):
    publisher, year, filepath = task
    try:
        text = ocr_image_api(_api, filepath)
        fields = extract_fields(text)
        return {
            "publisher": publisher,
            "year": year,
            "image_filename": os.path.basename(filepath),
            "name": fields["name"] or "",
            "birth_date": fields["birth_date"] or "",
            "death_date": fields["death_date"] or "",
            "raw_text": fields["raw_text"].replace("\x0c", "").strip(),
        }
    except Exception as e:
        return {
            "publisher": publisher,
            "year": year,
            "image_filename": os.path.basename(filepath),
            "name": "",
            "birth_date": "",
            "death_date": "",
            "raw_text": f"__ERROR__: {e}",
        }


def already_done(out_csv):
    if not os.path.exists(out_csv):
        return set()
    done = set()
    with open(out_csv, newline="") as f:
        r = csv.DictReader(f)
        for row in r:
            done.add(row["image_filename"])
    return done


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    publishers = sorted(d for d in os.listdir(IMAGES) if os.path.isdir(os.path.join(IMAGES, d)))

    tasks = []
    for pub in publishers:
        pub_dir = os.path.join(IMAGES, pub)
        years = sorted(d for d in os.listdir(pub_dir) if os.path.isdir(os.path.join(pub_dir, d)))
        for year in years:
            year_dir = os.path.join(pub_dir, year)
            out_csv = os.path.join(OUT_DIR, pub, f"ocr_{year}.csv")
            done = already_done(out_csv)
            imgs = glob.glob(os.path.join(year_dir, "*.jpg")) + glob.glob(os.path.join(year_dir, "*.jpeg"))
            for fp in imgs:
                if os.path.basename(fp) not in done:
                    tasks.append((pub, year, fp))

    total = len(tasks)
    print(f"[{time.strftime('%F %T')}] {total:,} images to OCR (already-done images skipped)", flush=True)
    if total == 0:
        print("Nothing to do.", flush=True)
        return

    # shuffle so pathological images (rare, but occasionally clustered in a
    # single publisher/year folder) get spread evenly across worker chunks
    # instead of piling onto whichever workers happen to draw that folder
    import random
    random.seed(0)
    random.shuffle(tasks)

    os.makedirs(OUT_DIR, exist_ok=True)
    for pub in publishers:
        os.makedirs(os.path.join(OUT_DIR, pub), exist_ok=True)

    # keep one open, appending csv writer per (publisher, year)
    open_files = {}
    open_writers = {}

    def get_writer(pub, year):
        key = (pub, year)
        if key not in open_writers:
            out_csv = os.path.join(OUT_DIR, pub, f"ocr_{year}.csv")
            is_new = not os.path.exists(out_csv)
            f = open(out_csv, "a", newline="", encoding="utf-8")
            w = csv.DictWriter(f, fieldnames=FIELDNAMES)
            if is_new:
                w.writeheader()
            open_files[key] = f
            open_writers[key] = w
        return open_writers[key]

    start = time.time()
    done_count = 0
    errors = 0
    last_print = start

    with Pool(processes=20, initializer=init_worker) as pool:
        for result in pool.imap_unordered(worker, tasks, chunksize=10):
            w = get_writer(result["publisher"], result["year"])
            w.writerow(result)
            done_count += 1
            if result["raw_text"].startswith("__ERROR__"):
                errors += 1

            now = time.time()
            if now - last_print >= 20:
                last_print = now
                for f in open_files.values():
                    f.flush()
                elapsed = now - start
                rate = done_count / elapsed
                eta_hours = (total - done_count) / rate / 3600 if rate > 0 else float("inf")
                print(
                    f"[{time.strftime('%F %T')}] {done_count:,}/{total:,} "
                    f"({done_count/total:.1%}) rate={rate:.1f}/s errors={errors} "
                    f"ETA={eta_hours:.1f}h",
                    flush=True,
                )

    for f in open_files.values():
        f.flush()
        f.close()

    elapsed = time.time() - start
    print(f"[{time.strftime('%F %T')}] DONE. {done_count:,} images OCR'd in {elapsed/3600:.2f}h, {errors} errors", flush=True)


if __name__ == "__main__":
    main()
