# Tables

The paper's tables, as produced by the scripts in this repository (see the README for
which script writes which table). Aggregates only.

## Tables 1 and S1. Religious-icon detector performance by period (crop level)

- **Sample.** The 540 validation crops, coded by both coders (label rule in
  `docs/CODING.md`).
- **Weighting.** Reweighted to the corpus by the sampling strata.
- **Predictions.** Out-of-fold, from 5-fold cross-validation stratified by period ×
  label, repeated 10 times. The table shows the mean over the repetitions.

| Period | Sensitivity | Specificity | Positive predictive value | AUC |
|---|---|---|---|---|
| 2010–14 | 0.925 | 1.000 | 1.000 | 0.998 |
| 2015–19 | 0.912 | 0.996 | 0.982 | 0.988 |
| 2020–25 | 0.875 | 0.997 | 0.975 | 0.983 |
| All periods | 0.907 | 0.997 | 0.987 | 0.991 |

## Table 2. Notice-level validation (292 coded notices)

The 95% intervals come from 4,000 stratified bootstrap resamples.

| Measure | Sensitivity | Specificity | Prevalence, model | Prevalence, coded |
|---|---|---|---|---|
| Christian symbol | 0.898 [0.790, 0.981] | 0.975 [0.936, 1.000] | 0.238 | 0.244 [0.203, 0.291] |
| Portrait | 0.931 [0.850, 0.994] | 0.996 [0.989, 1.000] | 0.110 | 0.114 [0.096, 0.140] |

## Table 4. Trends in commemorative content (within-outlet binomial GLM)

| Outcome | Odds ratio per year | 95% CI | Fifteen-year odds multiplier |
|---|---|---|---|
| Christian icon | 0.934 | 0.923–0.945 | ×0.36 |
| Christian icon, 2025 vs. 2010 | 0.384 | 0.308–0.478 | — |
| Portrait of deceased | 1.109 | 1.101–1.117 | ×4.73 |
| Sky or landscape imagery | 1.082 | 1.061–1.104 | ×3.26 |
| Any graphic | 1.005 | 0.992–1.018 | ×1.07 |
| Second-person forms | 1.040 | 1.035–1.046 | ×1.81 |

## Table 5. Visual and verbal channels

| Channel | Outcome | Odds ratio per year | Fifteen-year odds multiplier |
|---|---|---|---|
| Visual | Christian icon | 0.934 | ×0.36 |
| Verbal | Catholic ritual vocabulary | 0.936 | ×0.37 |
| Verbal | Transcendent language | 0.973 | ×0.67 |
| Verbal | Clergy mentioned | 0.971 | ×0.64 |
| Verbal | Second-person forms | 1.040 | ×1.81 |

## Table 6. Kitagawa decomposition by decedent cohort

| Component | Change (percentage points) | Share of total |
|---|---|---|
| Observed change (45.3% to 17.7%) | −27.6 | 100% |
| Decedent cohort composition | −5.42 | 19.7% |
| Within cohort strata | −22.14 | 80.3% |

## Table 7. Christian iconography by producer group

The model is a binomial GLM on outlet-year cells within each group (n ≥ 5), with outlet
fixed effects and outlet-clustered standard errors.

| Producer group | Notices | 2010 | 2025 | Odds ratio per year | 95% CI | p |
|---|---|---|---|---|---|---|
| Spouse alone | 53,197 | 41.2% | 16.3% | 0.9315 | 0.9184–0.9448 | 8×10⁻²³ |
| Siblings alone | 23,678 | 56.8% | 23.1% | 0.9188 | 0.9056–0.9322 | 2×10⁻³⁰ |
| Spouse with descendants | 96,722 | 47.2% | 19.4% | 0.9331 | 0.9233–0.9430 | 1×10⁻³⁷ |
| Descendants alone | 212,706 | 47.5% | 23.4% | 0.9406 | 0.9277–0.9536 | 3×10⁻¹⁸ |
| Grandchildren alone | 4,032 | 42.2% | 17.1% | 0.9354 | 0.9052–0.9665 | 6×10⁻⁵ |
| Parents commemorating a child | 16,618 | 33.5% | 11.9% | 0.9299 | 0.9143–0.9457 | 3×10⁻¹⁷ |

The intervals overlap for every pair of groups.

## Table 8. Kitagawa decomposition within producer groups

| Producer group | Outcome | 2010–12 | 2023–25 | Change (pp) | Within strata (%) |
|---|---|---|---|---|---|
| Spouse | Iconography | 41.8% | 16.9% | −24.9 | 84.3 |
| Spouse | Vocabulary | 19.7% | 6.6% | −13.1 | 96.8 |
| Siblings | Iconography | 55.3% | 24.9% | −30.4 | 70.6 |
| Siblings | Vocabulary | 32.1% | 11.4% | −20.7 | 79.4 |
| Spouse and descendants | Iconography | 46.5% | 21.1% | −25.4 | 84.0 |
| Descendants | Iconography | 50.5% | 25.1% | −25.4 | 84.6 |
| Descendants | Vocabulary | 25.9% | 10.9% | −15.0 | 90.6 |

With single-year endpoints, the within-strata share is 92.5% for spouses and 85.9% for
siblings. Vocabulary here also counts *Jahresgedächtnis*.

## Table 9. Christian symbols and portraits in one notice

| Configuration | 2010 | 2017 | 2025 |
|---|---|---|---|
| Christian symbol only | 35.7% | 22.3% | 13.7% |
| Portrait only | 4.3% | 8.8% | 15.7% |
| Both | 0.7% | 1.1% | 1.7% |
| Neither | 59.3% | 67.8% | 68.9% |
| Co-occurrence odds ratio | 0.27 | 0.38 | 0.53 |
| *Among notices with any graphic:* | | | |
| Christian symbol | 54.8% | 36.3% | 23.5% |
| Portrait | 7.5% | 15.4% | 26.6% |
| Neither | 38.8% | 50.0% | 52.4% |

- **Odds-ratio intervals.** Woolf 95% intervals are 0.26–0.29 in 2010 and 0.51–0.54 in
  2025.
- **Crossing year.** Among notices with a graphic, the share with a portrait first
  reaches the share with a Christian symbol in 2024.
- **Outlets.** The odds ratio is below 1 in 21 of 24 outlets with enough data.

## Table S2. Measurement-error correction (Rogan–Gladen)

Sensitivity and specificity come from the mean out-of-fold probability of the Table 1
cross-validation, thresholded at 0.5:

| Period | Sensitivity | Specificity |
|---|---|---|
| 2010–14 | 0.925 | 1.000 |
| 2015–19 | 0.915 | 0.997 |
| 2020–25 | 0.875 | 0.998 |

| Estimate | 2010–14 | 2020–25 | Ratio |
|---:|---:|---:|---:|
| Raw model output | 32.4% | 17.2% | ×0.53 |
| Bias-corrected | 35.0% | 19.4% | ×0.56 [0.47, 0.67] |

The interval comes from 2,000 stratified bootstrap draws. The correction steepens the
decline in 36% of draws.

## Table S3. Birth year stated, by genre (%)

| Year | Todesanzeige | Danksagung | Jahrgedenken | Nachruf | Unclassified |
|---:|---:|---:|---:|---:|---:|
| 2010 | 84.7 | 12.0 | 37.2 | 6.9 | 40.6 |
| 2016 | 83.4 | 30.2 | 38.8 | 9.7 | 44.9 |
| 2019 | 83.1 | 32.6 | 42.1 | 10.4 | 46.9 |
| 2025 | 83.6 | 44.0 | 49.8 | 11.6 | 52.9 |

## Table S4. Genre composition and within-genre trend

| Genre | Share | Share 2010 | Share 2025 | Christian | Birth year stated | 2010 → 2025 |
|---|---:|---:|---:|---:|---:|---:|
| Todesanzeige | 48.7% | 51.9% | 53.3% | 27.6% | 83.0% | ×0.39 |
| Unclassified | 21.1% | 20.0% | 21.0% | 18.6% | 46.7% | ×0.40 |
| Danksagung | 17.9% | 16.7% | 15.4% | 22.4% | 32.8% | ×0.57 |
| Jahrgedenken | 6.8% | 6.1% | 4.2% | 20.5% | 41.9% | ×0.41 |
| Nachruf | 5.6% | 5.3% | 6.0% | 4.2% | 10.0% | ×0.93 |

Share 2010 and Share 2025 are for the balanced panel of 17 outlets. The last column is the
ratio of the 2025 to the 2010 Christian share.

## Table S5. Christian iconography trend, main specification

| Specification | OR / year | 95% CI | Outlets |
|---|---:|---:|---:|
| All outlets, SEs clustered by outlet | 0.934 | 0.923–0.945 | 38 |

## Table S6. Outlets, volumes and seat municipalities

| Portal | Notices | Seat municipality | Catholic share (%) |
|---|---:|---|---:|
| trauer-anzeigen.de | 646,969 | — | — |
| Trauer-in-NRW.de | 470,163 | — | — |
| www.wirtrauern.de | 335,887 | Köln, Stadt | 30.1 |
| trauer.merkur.de | 307,811 | München, Landeshauptstadt | 27.2 |
| traueranzeigen.noz.de | 272,839 | Osnabrück, Stadt | 29.4 |
| trauer.hna.de | 247,750 | Kassel, documenta-Stadt | 11.9 |
| sich-erinnern.de | 239,165 | — | — |
| trauer.rp-online.de | 235,907 | Düsseldorf, Stadt | 26.0 |
| gedenken.freiepresse.de | 231,902 | Chemnitz, Stadt | 2.2 |
| trauer.rheinpfalz.de | 224,559 | Ludwigshafen am Rhein, Stadt | 22.8 |
| trauer.nn.de | 206,339 | Nürnberg | 20.8 |
| trauer.shz.de | 200,656 | Flensburg, Stadt | 5.5 |
| www.trauer.ms | 198,041 | Münster, Stadt | 42.3 |
| trauer.nrw | 184,487 | — | — |
| trauer.schwaebische.de | 183,116 | Ravensburg, Stadt | 43.7 |
| saarbruecker-zeitung.trauer.de | 179,480 | Saarbrücken, Landeshauptstadt | 34.2 |
| trauer.kreiszeitung.de | 138,898 | Syke, Stadt | 6.1 |
| trauer.nordkurier.de | 137,473 | Neubrandenburg, Vier-Tore-Stadt | 2.8 |
| volksfreund.trauer.de | 134,053 | Trier, Stadt | 52.0 |
| trauer-in-thueringen.de | 132,180 | Erfurt, Stadt | 6.2 |
| trauer-rheinmain.de | 115,283 | Mainz, Stadt | 29.1 |
| www.trauerundgedenken.de | 97,559 | Heilbronn, Universitätsstadt | 18.8 |
| trauer.ovb-online.de | 82,307 | Rosenheim | 38.0 |
| trauer.flz.de | 59,957 | Ansbach | 19.8 |
| trauer.mannheimer-morgen.de | 55,802 | Mannheim, Universitätsstadt | 23.7 |
| trauer38.de | 55,355 | Braunschweig, Stadt | 12.0 |
| trauer.wuppertaler-rundschau.de | 55,159 | Wuppertal, Stadt | 19.1 |
| az.trauer.de | 55,054 | Aachen, Stadt | 37.7 |
| www.zvw-trauer.de | 48,336 | Waiblingen, Stadt | 19.9 |
| trauer.ga.de | 48,083 | Bonn, Stadt | 30.8 |
| trauer.wlz-online.de | 23,999 | Korbach, Hansestadt, Kreisstadt | 15.7 |
| trauer.hersfelder-zeitung.de | 21,612 | Bad Hersfeld, Kreisstadt | 12.6 |
| trauer.wz.de | 17,491 | Düsseldorf, Stadt | 26.0 |
| trauer.werra-rundschau.de | 16,428 | Eschwege, Kreisstadt | 11.7 |
| HamburgerTRAUER.de | 13,993 | Hamburg, Freie und Hansestadt | 8.5 |
| Harztrauer.de | 12,446 | Goslar, Stadt | 11.4 |
| TRAUERinBERLIN.de | 2,522 | Berlin, Stadt | 7.6 |
| Traueranzeigen-LB.de | 1,865 | Ludwigsburg, Stadt | 19.1 |

## Table S8. Within-stratum share of the decline in Christian iconography

| Specification | Start | End | Δ (pp) | Within strata | k | n |
|---|---:|---:|---:|---:|---:|---:|
| Main text (Table 6) | 45.3% | 17.7% | −27.6 | 80.3% | 6 | 335,867 |
| 10-year bins, 2010 vs 2025 | 45.0% | 17.7% | −27.3 | 82.9% | 12 | 337,861 |
| 5-year bins, 2010 vs 2025 | 45.0% | 17.7% | −27.3 | 82.1% | 21 | 337,208 |
| 10-year bins, pooled endpoints | 42.3% | 18.4% | −24.0 | 81.4% | 12 | 1,105,920 |
| 5-year bins, pooled endpoints | 42.3% | 18.4% | −24.0 | 80.5% | 23 | 1,105,672 |
| 5-year bins, death notices only | 44.6% | 19.6% | −24.9 | 79.8% | 20 | 756,540 |
| 5-year bins, died in year published | 42.9% | 18.8% | −24.1 | 79.4% | 20 | 960,157 |
| 5-year bins, both restrictions | 44.4% | 19.6% | −24.8 | 79.9% | 20 | 694,493 |
| 5-year bins, producer named | 47.4% | 22.6% | −24.8 | 85.2% | 17 | 90,756 |
| 5-year bins, producer not named | 41.5% | 18.1% | −23.4 | 80.0% | 23 | 1,012,782 |
| Balanced panel, 17 outlets | 45.3% | 18.1% | −27.2 | 80.6% | 6 | 231,560 |
| Balanced panel, outlet weights fixed | 41.0% | 19.4% | −21.6 | 76.1% | 6 | 231,560 |
| Decomposed within each outlet | 40.1% | 19.2% | −20.9 | 74.6% | 6 | 231,560 |

n: notices in the strata kept, both endpoints; the two excluded portals are dropped.
Last row: start, end and change are means of each outlet's values, weighted by the outlet's mean
annual notice volume.

Across the 13 rows, the within-strata share ranges from 74.6% to 85.2%. When producers
are named, the iconography gap between named and not named is 6.0 points in 2010
(50.3% vs 44.2%) and 4.8 points in 2025 (22.2% vs 17.4%).

Catholic ritual vocabulary, within-strata share for the same rows: 93.7, 89.3, 89.1, 90.0,
89.4, 92.4, 92.3, 92.3, 91.5, 89.5, 92.9, 92.0 and 93.5%.

## Section 3.1. Deaths in the covered districts

A district is covered throughout if the 17 balanced-panel outlets place at least one notice
in it in every year 2013–2024. There are 271 such districts. Deaths
(Eurostat `demo_r_magec3`) rise by 13.1% in them from 2013 to 2024,
against 12.7% nationally.

## Section 6.1. Second-person validation

Of 204 coded passages, the share addressing the deceased is
27.6% in 2010–14, 34.4% in 2015–19 and 49.3% in
2020–25 (z = 2.66, p = 0.008).

## Section 3.1. District range of Christian iconography

NUTS-3 districts with at least 200 placed notices: 285. Christian iconography ranges from
6.3% to 67.6%.

## Table S9. Mean age at death within five-year birth bins

| Birth bin | 2010 | 2015 | 2020 | 2025 |
|---|---:|---:|---:|---:|
| 1920–24 | 87.8 | 92.5 | 96.8 | 99.8 |
| 1925–29 | 82.9 | 87.7 | 92.4 | 96.8 |
| 1930–34 | 78.0 | 82.8 | 87.7 | 92.4 |
| 1935–39 | 72.9 | 77.8 | 82.8 | 87.6 |
| 1940–44 | 68.1 | 73.0 | 77.9 | 82.9 |
| 1945–49 | 62.7 | 67.6 | 72.4 | 77.5 |
| 1950–54 | 57.9 | 62.7 | 67.6 | 72.8 |

## Table S10. Composition of the balanced panel

| Year | Notices | Mean age at death | Birth year stated | Women (of resolved) |
|---:|---:|---:|---:|---:|
| 2010 | 194,985 | 76.7 | 56.2% | 47.2% |
| 2013 | 180,773 | 77.5 | 54.7% | 46.4% |
| 2016 | 234,466 | 78.1 | 57.7% | 46.5% |
| 2019 | 218,553 | 78.9 | 58.7% | 46.9% |
| 2022 | 249,561 | 80.1 | 61.1% | 46.0% |
| 2025 | 193,295 | 80.8 | 63.0% | 45.7% |

## Table S11. Markers of other faiths in notice text, per 10,000 notices

| Year | Notices | Islamic | Jewish | Orthodox | Other | Christian (%) |
|---:|---:|---:|---:|---:|---:|---:|
| 2010 | 195,408 | 3.8 | 0.7 | 0.5 | 0.1 | 25.3 |
| 2015 | 379,423 | 0.7 | 0.8 | 0.7 | 0.2 | 23.8 |
| 2020 | 372,083 | 0.8 | 1.4 | 0.4 | 0.3 | 15.3 |
| 2025 | 350,806 | 0.7 | 1.6 | 0.6 | 0.2 | 19.0 |

All four non-Christian markers together: 2.7 per 10,000 notices over 2010–2025.

## S13. Municipal-income terciles within outlets

There are 1,416,323 placed notices. The symbol flag is `n_C > 0`.

| Tercile | Christian iconography | Catholic population share |
|---|---:|---:|
| Lowest | 29.1% | 30.8% |
| Middle | 28.6% | 31.3% |
| Highest | 29.5% | 30.9% |

Across the 17 balanced outlets, the log change in volume correlates with the change in
iconography at r = +0.13.

## Section 3.2. Deduplicated corpus

The Table 4 specification is fitted on the full corpus and on the canonical notice of
every text-duplicate cluster.

| Outcome | Corpus | Notices | 2010 | 2025 | OR / year (95% CI) |
|---|---|---:|---:|---:|---|
| Christian symbol | full | 5,690,405 | 36.4% | 15.4% | 0.9339 (0.9229–0.9450) |
| Christian symbol | deduplicated | 4,892,510 | 36.5% | 15.6% | 0.9346 (0.9238–0.9455) |
| Portrait | full | 5,690,405 | 5.0% | 17.4% | 1.1092 (1.1012–1.1172) |
| Portrait | deduplicated | 4,892,510 | 4.8% | 15.5% | 1.1138 (1.1033–1.1244) |
| Any graphic | full | 5,690,405 | 66.5% | 65.4% | 1.0048 (0.9915–1.0183) |
| Any graphic | deduplicated | 4,892,510 | 66.9% | 64.8% | 1.0019 (0.9877–1.0163) |
