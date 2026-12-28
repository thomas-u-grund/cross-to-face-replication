#!/usr/bin/env python3
"""Aggregate genre x publisher x year, joined to the vision output."""
import csv, glob, os, re, sys, time
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from genre import classify
csv.field_size_limit(sys.maxsize)
P="."
YR=re.compile(r"(18[5-9]\d|19\d\d|20[0-2]\d)")
LEX={"transcend":re.compile(r"\bgott(es|e)?\b|auferstehung|ewige[nrs]? (ruhe|leben)|ewigkeit|\bhimmel|heimgegangen|erl(ö|oe)st",re.I),
     "cath_rit":re.compile(r"sechswochenamt|jahrged(ä|ae)chtnis|seelenamt|sterbeamt|requiem|pfarrkirche|rosenkranz",re.I),
     "second":re.compile(r"\bdu\b|\bdich\b|\bdir\b|\bdein(e|er|em|en|es)?\b",re.I)}
cells=defaultdict(Counter); t0=time.time()
files=sorted(glob.glob(f"{P}/data/ocr/*/ocr_*.csv"))
for fi,fp in enumerate(files,1):
    pub=os.path.basename(os.path.dirname(fp)); yr=int(os.path.basename(fp)[4:8])
    vis={}
    vf=f"{P}/work/vision/{pub}/vision_{yr}.csv"
    if os.path.exists(vf):
        for r in csv.DictReader(open(vf,newline="")):
            vis[r["image_filename"]]=(float(r["p_relig"] or 0)>=0.5,int(r["n_F"])>0)
    for r in csv.DictReader(open(fp,newline="",encoding="utf-8",errors="replace")):
        t=(r.get("raw_text") or "").strip()
        if not t or t.startswith("__ERROR__"): continue
        g=classify(t); c=cells[(pub,yr,g)]
        c["n"]+=1; c["chars"]+=len(t)
        if YR.search(r.get("birth_date") or ""): c["has_birth"]+=1
        for k,pat in LEX.items():
            if pat.search(t): c[k]+=1
        v=vis.get(r.get("image_filename",""))
        if v is not None:
            c["vis_n"]+=1
            if v[0]: c["relig"]+=1
            if v[1]: c["portrait"]+=1
    if fi%80==0: print(f"  {fi}/{len(files)} {time.time()-t0:.0f}s",flush=True)
F=["publisher","year","genre","n","vis_n","relig","portrait","transcend","cath_rit","second","has_birth","chars"]
out=f"{P}/work/analysis/genre_cells.csv"
with open(out,"w",newline="") as fh:
    w=csv.writer(fh); w.writerow(F)
    for (p,y,g),c in sorted(cells.items()): w.writerow([p,y,g]+[c[k] for k in F[3:]])
print(f"{len(cells):,} cells, {sum(c['n'] for c in cells.values()):,} notices, {(time.time()-t0)/60:.1f} min -> {out}")
