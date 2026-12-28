#!/usr/bin/env python3
"""Run the image pipeline over the corpus.

For every outlet-year in data/reference/<outlet>/vision_<year>.csv (used here as
the list of notices: same notices, same order), writes work/vision/<outlet>/vision_<year>.csv.
Resumable: an outlet-year whose output file exists is skipped; files are written to a
temporary name and renamed when complete.

    python3 run_corpus.py                 # everything
    python3 run_corpus.py --limit 2       # first two outlet-years (smoke test)

Settings: propose.py (MIN_NEIGHBOURS = 2, STRICT_FRAME = True), MAXC = 4, MIN_PX = 24,
model/probe.pkl (or PROBE). Image files that cannot be decoded get a record with no
regions (n_regions = 0) and are counted in the log.
"""
import argparse, csv, glob, os, shutil, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("FILL", "0")
os.environ.setdefault("MIN_NB", "2")
os.environ.setdefault("STRICT", "1")
import numpy as np
from vision_lib import embed, load_probe, notice_record, CLASSES
from stage1_crops import run

csv.field_size_limit(sys.maxsize)
P = "."
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(P, "work", "vision")
COLS = ["publisher", "year", "image_filename", "n_regions", "n_cand", "has_graphic", "p_relig",
        "top_class"] + ["n_" + c for c in CLASSES]
MIN_FREE_GB = 20


def log(msg):
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(os.path.join(P, "work", "vision_run.log"), "a") as fh:
        fh.write(line + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=16)
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    probe = load_probe(os.environ.get("PROBE", os.path.join(HERE, "..", "..", "model", "probe.pkl")))
    files = sorted(glob.glob(f"{P}/data/reference/*/vision_*.csv"))
    if a.limit:
        files = files[:a.limit]
    todo = [f for f in files if not os.path.exists(
        os.path.join(OUT, os.path.basename(os.path.dirname(f)), os.path.basename(f)))]
    log(f"start: {len(files)} publisher-years, {len(todo)} to do; probe {probe['meta']['labels'][:60]}...; "
        f"workers={a.workers}")
    t0 = time.time(); done = 0; failed_total = 0
    for k, f in enumerate(todo, 1):
        free = shutil.disk_usage(P).free / 1e9
        if free < MIN_FREE_GB:
            log(f"STOP: only {free:.1f} GB free"); return
        pub = os.path.basename(os.path.dirname(f)); yr = os.path.basename(f)[7:11]
        names = [r["image_filename"] for r in csv.DictReader(open(f, newline=""))]
        paths = [f"{P}/data/images/{pub}/{yr}/{n}" for n in names]
        recs, batch, failed = {}, [], 0

        def flush():
            nonlocal failed
            crops = [c for _, _, _, cs in batch for c in cs]
            X = embed(crops) if crops else np.zeros((0, 512), np.float32)
            j = 0
            for path, nreg, ncand, cs in batch:
                if nreg < 0:
                    failed += 1
                recs[path] = notice_record(max(nreg, 0), ncand, X[j:j + len(cs)], probe)
                j += len(cs)
            batch.clear()
        for r in run(paths, workers=a.workers):
            batch.append(r)
            if len(batch) >= 1000:
                flush()
        flush()
        d = os.path.join(OUT, pub); os.makedirs(d, exist_ok=True)
        tmp = os.path.join(d, f".vision_{yr}.csv.tmp")
        with open(tmp, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=COLS); w.writeheader()
            for n, p in zip(names, paths):
                w.writerow({"publisher": pub, "year": yr, "image_filename": n, **recs[p]})
        os.replace(tmp, os.path.join(d, f"vision_{yr}.csv"))
        done += len(names); failed_total += failed
        el = time.time() - t0
        log(f"{k}/{len(todo)} {pub}/{yr} {len(names):,} notices ({failed} undecodable) | total {done:,} | "
            f"{done/el:.1f}/s | elapsed {el/3600:.2f}h | free {free:.0f} GB")
    log(f"DONE. {done:,} notices in {(time.time()-t0)/3600:.2f}h; undecodable {failed_total}")


if __name__ == "__main__":
    main()
