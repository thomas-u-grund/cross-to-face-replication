# From Cross to Face: code

Code for *From Cross to Face: Religious Decline Within Cohorts in 5.7 Million German
Death Notices* (Thomas U. Grund and Julius Baum, RWTH Aachen University).

The repository holds code, the trained classifier (`model/probe.pkl`), the coding
documentation, and the paper's tables and figures (`results/`). It holds no notice
images, notice text, coded files or notice-level or cell-level data. The notices are
personal data and copyright works.

## Layout

```
scripts/1_collect/    crawler (R) and the portal list with extraction rules
scripts/2_ocr/        OCR, date extraction, catalogue deduplication
scripts/3_images/     graphic detection (stage 1), CLIP classifier (stage 2), training, Table 2
scripts/4_analysis/   cell files, models, decompositions, tables, figures; run_analysis.sh
model/probe.pkl       the trained classifier (logistic-regression coefficients and metadata)
results/              tables.md, figures/
docs/CODING.md        hand-coding samples, categories, coders, label rule
tools/                the two coding pages (instructions and categories only)
```

## What is needed

**Project directory.** Every script is run from one project directory (the *project
root*). The scripts read and write these folders relative to it:

| Folder | Content | Written by |
|---|---|---|
| `data/images/<outlet>/<year>/` | notice images | step 1 |
| `data/catalogues/`, `data/config/`, `data/logs/` | crawl catalogues, portal configuration, crawl summary | step 1 |
| `data/ocr/<outlet>/ocr_<year>.csv` | OCR text and extracted dates | step 2 |
| `data/reference/<outlet>/vision_<year>.csv` | input, see below | — |
| `data/dedup/members.csv` | input, see below | — |
| `data/validation/` | input, see below | — |
| `data/eurostat/demo_r_magec3.json` | Eurostat deaths by NUTS-3 region | step 4 (download) |
| `work/coding/` | second-person coding sample | step 2 |
| `work/vision/<outlet>/vision_<year>.csv` | one record per notice from the image pipeline | step 3 |
| `work/training/` | sampling strata, auxiliary crops, out-of-fold predictions | step 3 |
| `work/analysis/`, `work/logs/` | cell files and printed tables | step 4 |
| `results/figures/` | Figures 1-4 | step 4 |

**Inputs not produced by the code here:**

- `data/reference/`: a per-notice classification of the corpus, with the same columns as
  `work/vision`. Step 3 uses it for three things:
  - the list and order of notices;
  - the labels of the auxiliary bird and sky training crops;
  - the sampling strata of the two validation samples.
- `data/dedup/members.csv`: text-duplicate clusters. Columns: `cluster_id`, `publisher`,
  `year`, `image_filename`, `is_canonical`.
- `data/validation/`:
  - `validation_labels.csv`: the 540 crops, with sampling stratum and binary flag;
  - `codes_both.csv`: both coders' categories;
  - `crops/NNNN.png`: the 540 crop images;
  - `notice_sample.csv`: the 300 validation notices with their sampling strata;
  - `notice_codes.tsv`: the coder's notice-level codes;
  - `address_codes.tsv`: the second-person codes (`i`, `code`).

**Public tables included in the repository** (`scripts/4_analysis/`):
- `municipality_covariates.csv`: one row per municipality, with columns `ags8`, `name`,
  `NUTS3`, `kath22`, `gdp_eur_hab`.
  - Sources: Zensus 2022 (Statistisches Bundesamt) for the municipality names and the
    Roman Catholic share of the population; Eurostat for the NUTS-3 assignment and GDP
    per inhabitant of the NUTS-3 region.
  - The place index used to locate notices is built from the names.
- `publisher_region.csv`: each outlet's seat municipality, Land and Zensus 2022
  confessional shares of the seat.

**Software.**
- Python 3.11.4, with:
  - PyTorch 2.5.1+cu121, transformers 4.29.2 (CLIP `openai/clip-vit-base-patch32`,
    revision `3d74acf9a28c67741b2f4f2ea7635f0aaf6f0268`);
  - scikit-learn 1.3.0, statsmodels 0.14.0, pandas 1.5.3, numpy 1.24.3, scipy 1.10.1;
  - scikit-image 0.20.0, Pillow 9.4.0, matplotlib, gender-guesser 0.4.0;
  - tesserocr linked to Tesseract 5.5.1 / Leptonica 1.85.0, with the German model.
- R 4.6.0, with the packages loaded at the top of `scrape_portals.R`.

**Hardware.** Intel Core i7-12700K (20 logical CPUs), 125 GB RAM, NVIDIA RTX A4000.

## Run order

All commands are run from the project root. `REPO` is this repository.

1. **Collect.** `Rscript REPO/scripts/1_collect/scrape_portals.R`
   - It enumerates the outlets of the trauer.de partner directory, lists in
     `portal_configuration.csv`.
   - For each outlet and each year from 2010 to 2025, it pages through the dated search
     results and downloads the full-size notice image of every result.
   - Collection ran from 6 August to 2 September 2026.
2. **OCR.** `python3 REPO/scripts/2_ocr/run_ocr_pipeline.py`
   - It transcribes every image and reads the death date and birth year from the opening
     lines (`ocr_extract.py`). It ran for about 25 h at 61 images/s.
   - `python3 REPO/scripts/2_ocr/dedup_catalogue.py` collapses catalogue entries mirrored
     across outlets.
   - `python3 REPO/scripts/2_ocr/address_sample.py` draws the second-person coding sample
     (`work/coding/`), coded with `tools/address_coder`.
3. **Images.**
   1. `python3 REPO/scripts/3_images/sample.py`: auxiliary training notices and sampling
      strata.
   2. `python3 REPO/scripts/3_images/train_aux.py`: embeds the auxiliary crops.
   3. `python3 REPO/scripts/3_images/train_probe.py`: label rule, cross-validation
      (Table 1), the final probe. Set `CODER1_COL` and `CODER2_COL` to the coder columns
      of `codes_both.csv`.
   4. `python3 REPO/scripts/3_images/validate_notices.py`: Table 2.
   5. `python3 REPO/scripts/3_images/run_corpus.py`: the full corpus. This took about
      22 h at 73 notices/s with 16 stage-1 workers. It uses `model/probe.pkl` (override
      with `PROBE`).
4. **Analysis.** `bash REPO/scripts/4_analysis/run_analysis.sh`
   - It downloads the Eurostat table `demo_r_magec3` if `data/eurostat/` does not hold it.
   - It writes the cell files, prints every model and decomposition to `work/logs/`, and
     draws Figures 1-4. This took 34 min.
   - `results/tables.md` collects the values.

Seeds:
- Table 1 cross-validation: `random_state` 0-9.
- Table 2 bootstrap: `default_rng(1)`.
- Table S2 bootstrap: `default_rng(2000)`.
- Graphic-area sample: `random.Random(31337)`.
- CLIP inference is deterministic up to GPU floating-point order.

## Tables and figures

| Element | Script (`scripts/…`) | Output |
|---|---|---|
| Figure 1 | `4_analysis/draw_symbols.py` | `results/figures/fig1.png` |
| Figure 2 | `4_analysis/draw_composition.py` | `results/figures/fig2_composition.png` |
| Figure 3 | `4_analysis/paper_numbers.py` | `results/figures/fig3_cohorts.png` |
| Figure 4 | `4_analysis/draw_relation.py` | `results/figures/fig4_producers.png` |
| Table 1, Table S1 | `3_images/train_probe.py` | printed; `work/training/eval_handcoded_cv.csv` |
| Table 2; agreement with the reference classification (6,000 notices) | `3_images/validate_notices.py` | printed |
| Table 3 (lexicons) | patterns `TEXT` in `4_analysis/build_panel.py` | — |
| Tables 4, 5, S5 | `4_analysis/build_panel.py`, `analyse_trends.py` | `work/logs/analyse_trends.txt` |
| Table 6, Table S8 row 12 | `4_analysis/enrich_panel.py`, `decompose_fixed.py` | `work/logs/decompose_fixed.txt` |
| Table 7 | `4_analysis/relation_pass.py`, `analyse_relation.py`, `relation_ci.py` | `work/logs/analyse_relation.txt`, `relation_ci.txt` |
| Table 8 | `4_analysis/relation_cohort_pass.py`, `decompose_producer.py` | `work/logs/decompose_producer.txt` |
| Table 9 | `4_analysis/joint_pass.py`, `analyse_joint.py`, `paper_numbers.py` | `work/logs/analyse_joint.txt`, `paper_numbers.json` |
| Table S2 | `4_analysis/validation_tables.py` | `work/logs/validation_tables.json` |
| Tables S3, S4 | `4_analysis/genre.py`, `genre_pass.py`, `paper_numbers.py` | `paper_numbers.json` |
| Table S6 | `paper_numbers.py` (crawl summary, `publisher_region.csv`) | `paper_numbers.json` |
| Table S8 rows 1-11, 13; Table S9 | `4_analysis/robust_pass.py`, `paper_numbers.py` | `paper_numbers.json` |
| Table S10 | `4_analysis/enrich_panel.py`, `paper_numbers.py` | `paper_numbers.json` |
| Table S11 | `4_analysis/build_panel.py`, `paper_numbers.py` | `paper_numbers.json` |
| S13 terciles, attrition | `4_analysis/placed_pass.py`, `paper_numbers.py` | `paper_numbers.json` |
| District range; deaths in covered districts (section 3.1) | `4_analysis/place_pass.py`, `paper_numbers.py` | `paper_numbers.json` |
| Deduplicated corpus (section 3.2) | `4_analysis/dedup_check.py` | `work/logs/dedup_check.txt` |
| Median age at death, birth-year availability, style measures, search pages, repeated listing | `4_analysis/robust_pass.py`, `build_panel.py`, `paper_numbers.py` | `paper_numbers.json` |
| Second-person validation (section 6.1) | `2_ocr/address_sample.py`, `4_analysis/paper_numbers.py` | `paper_numbers.json` |
| Authorship | `4_analysis/authorship_pass.py`, `analyse_authorship.py` | `work/logs/analyse_authorship.txt` |
| Outlet slopes and their correlation | `4_analysis/analyse_comovement.py` | `work/logs/analyse_comovement.txt` |
| Private funerals (section 6.5) | `4_analysis/private_funeral_pass.py` | `work/logs/private_funeral_pass.txt` |
| Graphic area, type height (section 6.5, S5) | `4_analysis/graphic_area.py` | `work/logs/graphic_area.txt` |

Table S7 summarises the publishers' written answers about technical and price changes; it is
not computed.

Figures the paper cites from outside sources: deaths in Germany (Statistisches Bundesamt) and
the notice volumes two portals report for themselves (about 17,800 and 4,700).
