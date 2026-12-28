#!/usr/bin/env python3
"""Stage 2: CLIP ViT-B/32 embeddings, the probe, and the per-notice record.

The per-notice record (one row of work/vision/<outlet>/vision_<year>.csv):

  n_regions    regions proposed by stage 1 (graphic candidates and display type), at most 8
  n_cand       graphic candidates passed to the classifier, at most 4 (largest first)
  n_B ... n_X  candidates per class; candidates smaller than 24 px are not classified
  has_graphic  1 if any classified candidate is not display type (T)
  p_relig      the largest probability of the Christian-icon class (C) over the candidates,
               from the binary probe (C against everything else)
  top_class    class of the candidate with the largest p_relig

Classes: B bird, C Christian icon, E emblem/crest/logo, F portrait photograph,
P plant, S sky/landscape, T display type, X other.
Notice-level measures: Christian symbol = p_relig >= 0.5, portrait = n_F > 0.
Crops are cut in colour with a 4% margin, reduced to at most 256 px and padded to a square
on white before CLIP, so that CLIP's centre crop does not cut tall symbols.
"""
import os, pickle
import numpy as np
import torch
from PIL import Image

CLASSES = ["B", "C", "E", "F", "P", "S", "T", "X"]
MODEL = "openai/clip-vit-base-patch32"
MAXC = 4          # candidates classified per notice
MIN_PX = 24       # smaller crops are not classified

_model = _proc = _dev = None


def clip():
    global _model, _proc, _dev
    if _model is None:
        from transformers import CLIPModel, CLIPProcessor
        _dev = "cuda" if torch.cuda.is_available() else "cpu"
        _model = CLIPModel.from_pretrained(MODEL).to(_dev).eval()
        _proc = CLIPProcessor.from_pretrained(MODEL)
    return _model, _proc, _dev


def square(img, size=256):
    img = img.convert("RGB")
    img.thumbnail((size, size), Image.LANCZOS)
    s = max(img.size)
    out = Image.new("RGB", (s, s), "white")
    out.paste(img, ((s - img.width) // 2, (s - img.height) // 2))
    return out


@torch.no_grad()
def embed(images, batch=256):
    """L2-normalised CLIP image embeddings (n x 512, float32)."""
    model, proc, dev = clip()
    out = []
    for i in range(0, len(images), batch):
        inp = proc(images=[square(im) for im in images[i:i + batch]], return_tensors="pt").to(dev)
        f = model.get_image_features(**inp)
        if not torch.is_tensor(f):            # newer transformers return an output object
            f = f.pooler_output if hasattr(f, "pooler_output") else f[0]
        f = f / f.norm(dim=-1, keepdim=True)
        out.append(f.float().cpu().numpy())
    return np.vstack(out) if out else np.zeros((0, 512), np.float32)


def load_probe(path):
    with open(path, "rb") as fh:
        return pickle.load(fh)


def notice_record(n_regions, n_cand, cand_feats, probe):
    """Combine the classified candidates of one notice into its record."""
    rec = {"n_regions": n_regions, "n_cand": n_cand, "has_graphic": 0, "p_relig": 0.0, "top_class": ""}
    for c in CLASSES:
        rec["n_" + c] = 0
    if cand_feats is None or len(cand_feats) == 0:
        return rec
    cls = probe["multi"].predict(cand_feats)
    pr = probe["bin"].predict_proba(cand_feats)[:, 1]
    for c in cls:
        rec["n_" + c] += 1
    rec["has_graphic"] = int(any(c != "T" for c in cls))
    k = int(np.argmax(pr))
    rec["p_relig"] = round(float(pr[k]), 4)
    rec["top_class"] = cls[k]
    return rec
