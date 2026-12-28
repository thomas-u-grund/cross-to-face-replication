#!/usr/bin/env python3
"""Image-based numbers of the paper computed from the cell files, and Figure 3.

    python3 paper_numbers.py ANALYSIS_DIR OUT_JSON [FIG3_PNG]

Elements:
  headline     Christian iconography and portraits 2010 and 2025, balanced panel (sections 1, 6.1, 6.5)
  attrition    S13: outlet volume change against change in iconography (17 balanced outlets)
  genre        Table S4 Christian column and 2010->2025 ratio; section 4.3
  cohort       birth year known vs not (section 4.3); by cohort, deaths 2015-19 (section 6.2); Figure 3
  table9       Table 9 with co-occurrence odds ratios, Woolf CIs, crossing year, outlets
  district     range of iconography across NUTS-3 districts (>= 200 placed notices), section 3.1
  terciles     S13 municipal-income terciles (placed_notices.csv; its symbol flag is n_C > 0)
  s8           Table S8 rows 1-13 and the producer-named comparison of section 6.2
The two excluded portals (rz_trauer_de, www_trauer_lueneburg_de) are dropped throughout.
"""
import glob, json, math, os, sys
import numpy as np
import pandas as pd

EXCL = {"rz_trauer_de", "www_trauer_lueneburg_de"}
A = sys.argv[1]
OUT = sys.argv[2]
FIG = sys.argv[3] if len(sys.argv) > 3 else None
R = {}


def rd(name):
    d = pd.read_csv(os.path.join(A, name))
    return d[~d.publisher.isin(EXCL)] if "publisher" in d else d


def r3(x):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(float(x), 4)


# ---------------------------------------------------------------- headline / panel
pan = rd("publisher_year_panel.csv")
y = pan.groupby("year")[["n", "relig", "portrait", "graphic", "plant", "sky", "crest"]].sum()
R["headline"] = {f"{c}_{yr}": r3(100 * y.loc[yr, c] / y.loc[yr, "n"])
                 for c in ("relig", "portrait", "graphic", "plant", "sky", "crest") for yr in (2010, 2025)}
per = np.where(pan.year <= 2014, "2010-14", np.where(pan.year <= 2019, "2015-19", "2020-25"))
pp = pan.assign(period=per).groupby("period")[["n", "relig"]].sum()
R["headline"].update({f"relig_{p}": r3(100 * pp.loc[p, "relig"] / pp.loc[p, "n"]) for p in pp.index})
full = pan[pan.n >= 100].groupby("publisher").year.nunique()
bal = full[full == 16].index
yb = pan[pan.publisher.isin(bal)].groupby("year")[["n", "relig", "portrait"]].sum()
R["headline"].update({"balanced_outlets": len(bal), "balanced_notices": int(pan[pan.publisher.isin(bal)].n.sum()),
                      "bal_relig_2010": r3(100 * yb.loc[2010, "relig"] / yb.loc[2010, "n"]),
                      "bal_relig_2025": r3(100 * yb.loc[2025, "relig"] / yb.loc[2025, "n"]),
                      "bal_portrait_2010": r3(100 * yb.loc[2010, "portrait"] / yb.loc[2010, "n"]),
                      "bal_portrait_2025": r3(100 * yb.loc[2025, "portrait"] / yb.loc[2025, "n"])})

# ---------------------------------------------------------------- attrition (S13)
b = pan[pan.publisher.isin(bal)].set_index(["publisher", "year"])
xs, ys, rows = [], [], []
for p in bal:
    n0, n1 = b.loc[(p, 2010), "n"], b.loc[(p, 2025), "n"]
    s0, s1 = b.loc[(p, 2010), "relig"] / n0, b.loc[(p, 2025), "relig"] / n1
    x = math.log(n1 / n0); yv = math.log((s1 / (1 - s1)) / (s0 / (1 - s0)))
    xs.append(x); ys.append(yv); rows.append((p, n1 / n0, math.exp(yv)))
rows.sort(key=lambda t: t[1])
R["attrition"] = {"r": r3(np.corrcoef(xs, ys)[0, 1]), "n_outlets": len(xs),
                  "lowest_volume_ratio": r3(rows[0][1]), "its_or": r3(rows[0][2]),
                  "highest_volume_ratio": r3(rows[-1][1]), "its_or_": r3(rows[-1][2])}

# ---------------------------------------------------------------- genre (Table S4, L150, L316)
g = rd("genre_cells.csv")
gs = {}
for gen, d in g.groupby("genre"):
    t = d.groupby("year")[["vis_n", "relig"]].sum()
    s10 = t.loc[2010, "relig"] / t.loc[2010, "vis_n"] if 2010 in t.index else float("nan")
    s25 = t.loc[2025, "relig"] / t.loc[2025, "vis_n"] if 2025 in t.index else float("nan")
    gs[gen] = {"pooled": r3(100 * d.relig.sum() / d.vis_n.sum()), "y2010": r3(100 * s10),
               "y2025": r3(100 * s25), "ratio_2025_2010": r3(s25 / s10)}
R["genre"] = gs

# ---------------------------------------------------------------- cohort
e = rd("enriched_cells.csv")
known = e[e.cohort != "unknown"]; unk = e[e.cohort == "unknown"]
R["cohort"] = {"known_pooled": r3(100 * known.relig.sum() / known.vis_n.sum()),
               "unknown_pooled": r3(100 * unk.relig.sum() / unk.vis_n.sum())}
e1519 = e[(e.year >= 2015) & (e.year <= 2019)].groupby("cohort")[["vis_n", "relig"]].sum()
R["cohort"].update({f"2015_19_{c}": r3(100 * e1519.loc[c, "relig"] / e1519.loc[c, "vis_n"]) for c in e1519.index})
COH = ["pre1920", "1920s", "1930s", "1940s", "1950s", "1960plus"]
if FIG:
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    t = e[e.cohort.isin(COH)].groupby(["cohort", "year"])[["vis_n", "relig"]].sum()
    fig, ax = plt.subplots(figsize=(7, 4.2), dpi=200)
    lab = {"pre1920": "born before 1920", "1960plus": "born 1960 or later"}
    for c in COH:
        s = t.loc[c]; s = s[s.vis_n >= 100]
        ax.plot(s.index, 100 * s.relig / s.vis_n, marker="o", ms=3, lw=1.5,
                label=lab.get(c, "born " + c))
    ax.set_xlabel("Year of the notice"); ax.set_ylabel("Christian iconography (% of notices)")
    ax.set_ylim(0, None); ax.grid(alpha=.3); ax.legend(frameon=False, fontsize=8, ncol=2)
    fig.tight_layout(); fig.savefig(FIG)

# ---------------------------------------------------------------- Table 9
j = rd("joint_cells.csv")
jy = j.groupby("year")[["n", "none", "relig_only", "port_only", "both", "graphic", "g_relig", "g_port", "g_other"]].sum()
t9 = {}
for yr in (2010, 2017, 2025):
    r = jy.loc[yr]
    orr = r.both * r.none / (r.relig_only * r.port_only)
    se = math.sqrt(1 / r.both + 1 / r.none + 1 / r.relig_only + 1 / r.port_only)
    t9[str(yr)] = {"relig_only": r3(100 * r.relig_only / r.n), "port_only": r3(100 * r.port_only / r.n),
                   "both": r3(100 * r.both / r.n), "none": r3(100 * r.none / r.n),
                   "or": r3(orr), "or_lo": r3(orr * math.exp(-1.96 * se)), "or_hi": r3(orr * math.exp(1.96 * se)),
                   "g_relig": r3(100 * r.g_relig / r.graphic), "g_port": r3(100 * r.g_port / r.graphic),
                   "g_other": r3(100 * r.g_other / r.graphic)}
cross = [int(yr) for yr in jy.index if jy.loc[yr, "g_port"] >= jy.loc[yr, "g_relig"]]
t9["first_year_portrait_ge_relig_among_graphic"] = cross[0] if cross else None
t9["notices"] = int(jy.n.sum())
# outlets with >= 2,000 notices in both 2010-12 and 2023-25; OR < 1 (upper 95% bound) in both
w = j.assign(win=np.where(j.year <= 2012, "early", np.where(j.year >= 2023, "late", None)))
w = w[w.win.notna()].groupby(["publisher", "win"])[["n", "none", "relig_only", "port_only", "both"]].sum()
elig = neg = negpt = 0
for p in w.index.get_level_values(0).unique():
    try:
        a, z = w.loc[(p, "early")], w.loc[(p, "late")]
    except KeyError:
        continue
    if a.n < 2000 or z.n < 2000:
        continue
    elig += 1
    ok = okpt = True
    for r in (a, z):
        cells = [r.both, r.none, r.relig_only, r.port_only]
        if min(cells) == 0:
            ok = okpt = False; continue
        orr = r.both * r.none / (r.relig_only * r.port_only)
        hi = orr * math.exp(1.96 * math.sqrt(sum(1 / c for c in cells)))
        ok &= hi < 1; okpt &= orr < 1
    neg += ok; negpt += okpt
t9.update({"outlets_eligible": elig, "outlets_or_upper_lt1_both": neg, "outlets_or_lt1_both": negpt})
R["table9"] = t9

# ---------------------------------------------------------------- district range
try:
    m = rd("municipality_cells.csv")
    cov = pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "municipality_covariates.csv"), dtype={"ags8": str})
    m["ags8"] = m.ags.astype(str).str.zfill(8)
    m = m.merge(cov[["ags8", "NUTS3"]], on="ags8", how="inner")
    d = m.groupby("NUTS3")[["n", "n_relig"]].sum()
    d = d[d.n >= 200]
    s = 100 * d.n_relig / d.n
    R["district"] = {"districts": int(len(d)), "min": r3(s.min()), "max": r3(s.max())}
except FileNotFoundError as ex:
    R["district"] = {"error": str(ex)}

# ---------------------------------------------------------------- income terciles (S13)
try:
    ns = pd.read_csv(os.path.join(A, "placed_notices.csv"), dtype={"ags": str},
                     usecols=["ags", "publisher", "sym_C"])
    ns = ns[~ns.publisher.isin(EXCL)]
    cov = pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "municipality_covariates.csv"), dtype={"ags8": str})
    ns["ags8"] = ns.ags.str.zfill(8).str[:8]
    ns = ns.merge(cov[["ags8", "gdp_eur_hab", "kath22"]], on="ags8", how="inner").dropna(subset=["gdp_eur_hab"])
    ns["terc"] = ns.groupby("publisher").gdp_eur_hab.transform(
        lambda s: pd.qcut(s.rank(method="first"), 3, labels=False))
    t = ns.groupby("terc")[["sym_C", "kath22"]].mean()
    R["terciles"] = {"symbol_nC": [r3(100 * v) for v in t.sym_C], "kath22": [r3(v) for v in t.kath22],
                     "n": int(len(ns)), "note": "symbol flag of placed_notices.csv is n_C > 0"}
except FileNotFoundError as ex:
    R["terciles"] = {"error": str(ex)}


# ---------------------------------------------------------------- Table S8 (Kitagawa)
def kitagawa(cells, strata_col, y0, y1, min_n=30, out="relig"):
    """cells: rows with year, stratum, n, relig. y0/y1: lists of years (pooled endpoints).
    Strata with >= min_n notices at both endpoints. Returns start, end, delta, within share, k, n."""
    a = cells[cells.year.isin(y0)].groupby(strata_col)[["n", out]].sum().rename(columns={out: "relig"})
    z = cells[cells.year.isin(y1)].groupby(strata_col)[["n", out]].sum().rename(columns={out: "relig"})
    k = a.index.intersection(z.index)
    k = [s for s in k if a.loc[s, "n"] >= min_n and z.loc[s, "n"] >= min_n]
    a, z = a.loc[k], z.loc[k]
    wa, wz = a.n / a.n.sum(), z.n / z.n.sum()
    ra, rz = a.relig / a.n, z.relig / z.n
    start, end = (wa * ra).sum(), (wz * rz).sum()
    within = (((wa + wz) / 2) * (rz - ra)).sum()
    return {"start": r3(100 * start), "end": r3(100 * end), "delta": r3(100 * (end - start)),
            "within_pct": r3(100 * within / (end - start)), "k": len(k), "n": int(a.n.sum() + z.n.sum())}


s8 = {}
ec = e[e.cohort.isin(COH)].rename(columns={"vis_n": "nn"})
ec = ec.assign(n=ec.nn)
s8["row1_main_6strata"] = kitagawa(ec, "cohort", [2010], [2025], min_n=0)
try:
    rb = rd("robust_cells.csv")
    rb["b10"] = rb.birth5 // 10 * 10
    P0, P1 = [2010, 2011, 2012], [2023, 2024, 2025]
    s8["row2_10yr"] = kitagawa(rb, "b10", [2010], [2025])
    s8["row3_5yr"] = kitagawa(rb, "birth5", [2010], [2025])
    s8["row4_10yr_pooled"] = kitagawa(rb, "b10", P0, P1)
    s8["row5_5yr_pooled"] = kitagawa(rb, "birth5", P0, P1)
    s8["row6_death_notices"] = kitagawa(rb[rb.genre == "todesanzeige"], "birth5", P0, P1)
    s8["row7_died_this_year"] = kitagawa(rb[rb.died_this_year == 1], "birth5", P0, P1)
    s8["row8_both"] = kitagawa(rb[(rb.genre == "todesanzeige") & (rb.died_this_year == 1)], "birth5", P0, P1)
    s8["row9_producer_named"] = kitagawa(rb[rb.has_producer == 1], "birth5", P0, P1)
    s8["row10_not_named"] = kitagawa(rb[rb.has_producer == 0], "birth5", P0, P1)
    # L264: producer-named vs not, endpoint iconography
    for yr in (2010, 2025):
        t = rb[rb.year == yr].groupby("has_producer")[["n", "relig"]].sum()
        s8[f"L264_{yr}_named"] = r3(100 * t.loc[1, "relig"] / t.loc[1, "n"])
        s8[f"L264_{yr}_not"] = r3(100 * t.loc[0, "relig"] / t.loc[0, "n"])
except FileNotFoundError as ex:
    s8["robust_error"] = str(ex)
# rows 11-13: balanced outlets; fixed outlet weights; within each outlet
eb = ec[ec.publisher.isin(bal)]
s8["row11_balanced"] = kitagawa(eb, "cohort", [2010], [2025], min_n=0)
vol = pan[pan.publisher.isin(bal)].groupby("publisher").n.mean()
num = den = st = en = 0.0
for p in bal:
    k = kitagawa(ec[ec.publisher == p], "cohort", [2010], [2025], min_n=0)
    if k["delta"] in (None, 0):
        continue
    num += vol[p] * k["delta"] * k["within_pct"] / 100; den += vol[p] * k["delta"]
    st += vol[p] * k["start"]; en += vol[p] * k["end"]
# start, end and change are outlet-volume-weighted means of each outlet's values
s8["row13_within_each_outlet"] = {"start": r3(st / vol.sum()), "end": r3(en / vol.sum()),
                                  "within_pct": r3(100 * num / den), "delta_weighted": r3(den / vol.sum())}
R["s8"] = s8

# ---------------------------------------------------------------- Table S8, Catholic ritual vocabulary
v8 = {"row1_main_6strata": kitagawa(ec, "cohort", [2010], [2025], min_n=0, out="cath_rit")}
if "rb" in dir():
    for name, cells, col, y0, y1 in (("row2_10yr", rb, "b10", [2010], [2025]), ("row3_5yr", rb, "birth5", [2010], [2025]),
                                     ("row4_10yr_pooled", rb, "b10", P0, P1), ("row5_5yr_pooled", rb, "birth5", P0, P1),
                                     ("row6_death_notices", rb[rb.genre == "todesanzeige"], "birth5", P0, P1),
                                     ("row7_died_this_year", rb[rb.died_this_year == 1], "birth5", P0, P1),
                                     ("row8_both", rb[(rb.genre == "todesanzeige") & (rb.died_this_year == 1)], "birth5", P0, P1),
                                     ("row9_producer_named", rb[rb.has_producer == 1], "birth5", P0, P1),
                                     ("row10_not_named", rb[rb.has_producer == 0], "birth5", P0, P1)):
        v8[name] = kitagawa(cells, col, y0, y1, out="cath_rit")
v8["row11_balanced"] = kitagawa(eb, "cohort", [2010], [2025], min_n=0, out="cath_rit")
num = den = 0.0
for p in bal:
    k = kitagawa(ec[ec.publisher == p], "cohort", [2010], [2025], min_n=0, out="cath_rit")
    if k["delta"] in (None, 0):
        continue
    num += vol[p] * k["delta"] * k["within_pct"] / 100; den += vol[p] * k["delta"]
v8["row13_within_each_outlet"] = {"within_pct": r3(100 * num / den), "delta_weighted": r3(den / vol.sum())}
R["s8_vocabulary"] = v8

# ---------------------------------------------------------------- style of the notice (section 6.5), balanced panel
st = e[e.publisher.isin(bal)].groupby("year")[["n", "chars", "words", "uniq", "boiler_sum"]].sum()
R["style"] = {str(yr): {"chars": r3(r.chars / r.n), "words": r3(r.words / r.n), "type_token": r3(r.uniq / r.words),
                        "boilerplate": r3(r.boiler_sum / r.n)} for yr, r in st.loc[[2010, 2020, 2021, 2025]].iterrows()}
p2021 = st.loc[[2020, 2021]].sum()
R["style"]["2020-21"] = {"chars": r3(p2021.chars / p2021.n), "boilerplate": r3(p2021.boiler_sum / p2021.n)}

# ---------------------------------------------------------------- age at death and birth-year availability (section 4.3)
ag = rd("age_at_death.csv")
cum = ag.groupby("age").n.sum().sort_index().cumsum()
R["median_age_at_death"] = int(cum.index[cum.searchsorted(cum.iloc[-1] / 2)])
gt = rd("genre_cells.csv")
gt = gt[gt.genre == "todesanzeige"].groupby("year")[["has_birth", "n"]].sum()
R["todesanzeige_birth_year_slope_pp"] = r3(np.polyfit(gt.index, 100 * gt.has_birth / gt.n, 1)[0])

# ---------------------------------------------------------------- repeated Islamic listing (S13)
R["islam_repeats"] = pd.read_csv(os.path.join(A, "islam_repeats.csv")).set_index("year").loc[2010].to_dict()

# ---------------------------------------------------------------- crawl: search pages per outlet (S8)
sp = {}
for f in glob.glob("data/catalogues/*/*/search_page_log_*.csv"):
    pub = f.split(os.sep)[-3]
    sp[pub] = sp.get(pub, 0) + sum(1 for _ in open(f, encoding="utf-8", errors="replace")) - 1
R["search_pages"] = dict(sorted(sp.items(), key=lambda kv: kv[1]))

# ---------------------------------------------------------------- deaths in covered districts (section 3.1)
# Eurostat demo_r_magec3 (deaths, NUTS 3, both sexes, all ages), saved by run_analysis.sh.
# A district is covered throughout if the balanced-panel outlets place at least one notice
# in it in every year 2013-2024.
ej = json.load(open("data/eurostat/demo_r_magec3.json"))
gi = {v: k for k, v in ej["dimension"]["geo"]["category"]["index"].items()}
ti = {v: k for k, v in ej["dimension"]["time"]["category"]["index"].items()}
nt = len(ti)
de = pd.DataFrame([(gi[int(k) // nt], int(ti[int(k) % nt]), v) for k, v in ej["value"].items()],
                  columns=["NUTS3", "year", "deaths"])
de = de[de.NUTS3.str.match(r"^DE[0-9A-Y]..$")]
mc = rd("municipality_cells.csv")
mc["ags8"] = mc.ags.astype(str).str.zfill(8)
mc = mc.merge(pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "municipality_covariates.csv"),
                          dtype={"ags8": str})[["ags8", "NUTS3"]], on="ags8")
yrs = mc[mc.publisher.isin(bal) & mc.year.between(2013, 2024)].groupby("NUTS3").year.nunique()
covd = set(yrs[yrs == 12].index)
dn = de.groupby("year").deaths.sum()
dc = de[de.NUTS3.isin(covd)].groupby("year").deaths.sum()
R["deaths_2013_2024"] = {"districts_covered": len(covd), "covered_change_pct": r3(100 * (dc[2024] / dc[2013] - 1)),
                         "national_change_pct": r3(100 * (dn[2024] / dn[2013] - 1))}

# ---------------------------------------------------------------- Table S3: birth year stated by genre
g3 = rd("genre_cells.csv")
g3 = g3[g3.year.isin([2010, 2016, 2019, 2025])].groupby(["year", "genre"])[["has_birth", "n"]].sum()
R["tableS3"] = {f"{y}_{gname}": r3(100 * r.has_birth / r.n) for (y, gname), r in g3.iterrows()}

# ---------------------------------------------------------------- Table S4: genre shares
g4 = rd("genre_cells.csv")
t4 = g4.groupby("genre")[["n", "has_birth"]].sum()
gb = g4[g4.publisher.isin(bal)]
R["tableS4_shares"] = {gname: {"share": r3(100 * t4.loc[gname, "n"] / t4.n.sum()),
                               "share_2010_balanced": r3(100 * gb[(gb.year == 2010) & (gb.genre == gname)].n.sum() / gb[gb.year == 2010].n.sum()),
                               "share_2025_balanced": r3(100 * gb[(gb.year == 2025) & (gb.genre == gname)].n.sum() / gb[gb.year == 2025].n.sum()),
                               "birth_year_stated": r3(100 * t4.loc[gname, "has_birth"] / t4.loc[gname, "n"])}
                       for gname in t4.index}

# ---------------------------------------------------------------- Table S6: outlets
HERE = os.path.dirname(os.path.abspath(__file__))
crawl = pd.read_csv("data/logs/overall_pipeline_summary.csv")
crawl = crawl[~crawl.publisher_id.isin(EXCL)]
vol = crawl.groupby(["publisher_id", "website"]).downloaded_or_existing_images.sum().reset_index()
seat = pd.read_csv(os.path.join(HERE, "publisher_region.csv"))
vol = vol.merge(seat, left_on="publisher_id", right_on="publisher", how="left").sort_values(
    "downloaded_or_existing_images", ascending=False)
R["tableS6"] = [{"portal": w.split("://", 1)[-1].rstrip("/"), "notices": int(v),
                 "seat": m if isinstance(m, str) else "", "kath_pct": r3(k)}
                for w, v, m, k in zip(vol.website, vol.downloaded_or_existing_images,
                                      vol.matched_gemeinde, vol.kath_pct)]

# ---------------------------------------------------------------- Table S9: mean age at death by birth bin
rb9 = rd("robust_cells.csv")
rb9 = rb9[rb9.year.isin([2010, 2015, 2020, 2025]) & rb9.birth5.between(1920, 1950)]
a9 = rb9.groupby(["birth5", "year"])[["age_sum", "age_n"]].sum()
R["tableS9"] = {f"{b}-{b + 4}_{yr}": r3(r.age_sum / r.age_n) for (b, yr), r in a9.iterrows()}

# ---------------------------------------------------------------- Table S10: balanced panel composition
eb10 = e[e.publisher.isin(bal)]
s10 = {}
for yr in (2010, 2013, 2016, 2019, 2022, 2025):
    z = eb10[eb10.year == yr]
    gsum = z.groupby("gender").n.sum()
    s10[str(yr)] = {"notices": int(z.n.sum()), "mean_age": r3(z.age_sum.sum() / z.age_n.sum()),
                    "birth_year_stated": r3(100 * z.age_n.sum() / z.n.sum()),
                    "women_of_resolved": r3(100 * gsum.get("female", 0) / (gsum.get("female", 0) + gsum.get("male", 0)))}
R["tableS10"] = s10

# ---------------------------------------------------------------- Table S11: markers of other faiths
p11 = pd.read_csv(os.path.join(A, "publisher_year_panel.csv")).groupby("year")[
    ["ocr_n", "f_islam", "f_jewish", "f_orthodox", "f_other", "f_christian"]].sum()
R["tableS11"] = {str(yr): {"notices": int(r.ocr_n),
                           **{k: r3(1e4 * r["f_" + k] / r.ocr_n) for k in ("islam", "jewish", "orthodox", "other")},
                           "christian_pct": r3(100 * r.f_christian / r.ocr_n)}
                 for yr, r in p11.loc[[2010, 2015, 2020, 2025]].iterrows()}

# ---------------------------------------------------------------- second-person validation (section 6.1)
man = pd.read_csv("work/coding/address_manifest.csv")
cod = pd.read_csv("data/validation/address_codes.tsv", sep="\t")
ad = man.merge(cod, on="i")
ad["y"] = (ad.code == "deceased").astype(int)
ga = ad.groupby("period").y.agg(["sum", "count"])
a0, a1 = ga.loc["2010-14"], ga.loc["2020-25"]
pp_ = (a0["sum"] + a1["sum"]) / (a0["count"] + a1["count"])
z_ = (a1["sum"] / a1["count"] - a0["sum"] / a0["count"]) / math.sqrt(pp_ * (1 - pp_) * (1 / a0["count"] + 1 / a1["count"]))
R["second_person_validation"] = {"coded": int(len(ad)),
                                 **{p: r3(100 * r["sum"] / r["count"]) for p, r in ga.iterrows()},
                                 "z": r3(z_), "p": r3(math.erfc(abs(z_) / math.sqrt(2)))}

with open(OUT, "w") as fh:
    json.dump(R, fh, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
print(json.dumps(R, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
