# Hand coding

The paper uses three hand-coding exercises. The coded files and the coded crops and
notices are not in this repository. `tools/` holds the two coding pages; they contain
instructions and category definitions only. Both pages store progress in the browser and
export the codes as text.

Every exercise shuffled the presentation order and showed coders neither strata nor model
predictions. Every stratified sample is reweighted to the corpus by stratum population.

## 1. Crop validation and training labels (Table 1)

- **Sample.** 540 graphic crops: 3 periods (2010-14, 2015-19, 2020-25) × 2 predicted
  classes (religious or not) × 90 crops.
  - The first non-text region of each sampled notice was cut; minimum 24 × 24 px,
    thumbnail 256 px.
  - Crops were shown on contact sheets of 60, shuffled, so that period and prediction
    could not be inferred.
- **Categories.** Eleven:
  - cross; cross with plant; praying hands; angel or other religious;
  - plant; bird or animal; sky or landscape; portrait; emblem or crest;
  - text or display type; unclear.
  - These map to the classifier's eight classes as follows: the four religious
    categories → C; plant → P; bird → B; sky → S; portrait → F; emblem → E; text → T;
    unclear → X.
- **Coders.** Two, coding independently.
  - 537 crops were coded by both. They agreed on the category for 509 and on the
    religious/non-religious distinction for 536 (Cohen's κ = 0.996).
- **Label rule** (`scripts/3_images/train_probe.py`):
  - If the coders agree, or differ within one class, that class (516 crops).
  - If only coder 1 coded a crop, coder 1's category (3 crops).
  - If they differ across classes (21 crops), the category consistent with the binary flag
    of the validation label file, if exactly one is (1 crop); otherwise coder 1's
    (20 crops).
- **Use.**
  - The 540 crops train the probe, with 300 auxiliary bird and 300 auxiliary sky crops
    added because those classes are thin among the 540.
  - Table 1 is 5-fold cross-validation on the 540 crops, stratified by period × label and
    repeated 10 times.
  - Table S2 uses the same out-of-fold predictions.

## 2. Notice-level validation (Table 2)

- **Question.** Does a notice carry a Christian symbol or a portrait? This is the
  analysis unit, as opposed to whether one crop is classified correctly.
- **Sample.** 300 notices, stratified by period (three) × religious (yes/no) × portrait
  (yes/no) as predicted. That gives twelve strata of 25 notices each.
- **Presentation.** The coder sees every non-text region of a notice as tiles, with no
  text: sprite sheets, 8 columns, 260 px tiles.
- **Tool.** `tools/notice_coder/coder.html`, one notice at a time.

  | Key | Category | Rule shown to the coder |
  |---|---|---|
  | 1 | Religious symbol | cross or crucifix, praying hands, church, angel, rosary, chalice, Star of David, crescent; a dove counts when it reads as religious rather than ornamental; wheat or roses arranged with a cross are religious (tick plant as well if both are clearly present) |
  | 2 | Portrait | photograph of a person, or a drawn or painted likeness |
  | 3 | Plant or flower | flowers, roses, wheat, leaves, branches, trees |
  | 4 | Bird | any bird, including a dove read as ornamental |
  | 5 | Landscape or sky | horizons, clouds, sunsets, water, mountains, paths |
  | 6 | Emblem or logo | club crest, company mark, union or fire-brigade badge |
  | 7 | Other graphic | candles, hearts, musical notes, hands, abstract rules and ornaments |
  | 0 | No graphic at all | |

  The coder judges the notice as a whole: if any tile shows a cross, it is religious. A
  tile that is not a graphic (stray text, smudge, scan artefact) is left out. "Too unclear
  to call" is used only if that is all that is visible.
- **Coders.** One. 292 of the 300 notices were coded; 8 were too unclear.
- **Analysis.** `scripts/3_images/validate_notices.py`:
  - reweighting by stratum population;
  - 95% intervals from 4,000 stratified bootstrap resamples.
- The 300 notices are not used for training.

## 3. Second-person address (sections 4.2 and 6.1)

- **Sample.** Passages containing an informal second-person form, stratified by period.
  - The coder sees the sentence containing the highlighted word, not the notice.
  - Every token of the extracted name field, and any adjacent capitalised name-like
    token, is removed before display.
  - `scripts/2_ocr/address_sample.py` draws 270 passages, 90 per period; 204 were coded.
- **Tool.** `tools/address_coder/coder.html`. Five categories for the highlighted word:

  | Key | Category | Rule shown |
  |---|---|---|
  | 1 | The deceased | the notice speaks to the person who died ("Du fehlst uns", "Deine Kinder"); includes personal messages and the conventional sign-off, and verse that clearly addresses the deceased |
  | 2 | Nobody in particular | quoted verse or scripture where "du" is generic or addresses the reader (e.g. Psalm 91) |
  | 3 | Someone else | the mourners, the reader, God, another living person |
  | 4 | Not a real match | OCR noise, a fragment, not a second-person form |
  | 5 | Cannot tell | genuinely ambiguous, use sparingly |
