#!/bin/bash
# Step 4: every table and figure of the paper from the image output (work/vision), the OCR
# text (data/ocr) and the inputs in data/. Run from the project root:
#     bash /path/to/repo/scripts/4_analysis/run_analysis.sh
# Cell files go to work/analysis, logs to work/logs, figures to results/figures.
set -e
S="$(cd "$(dirname "$0")" && pwd)"
A=work/analysis; L=work/logs; F=results/figures
mkdir -p "$A" "$L" "$F"
n=$(cat work/vision/*/vision_*.csv | grep -vc '^publisher,')
echo "image records: $n"

echo "== corpus passes (parallel)"
pids=()
for s in build_panel enrich_panel genre_pass authorship_pass relation_pass relation_cohort_pass joint_pass place_pass placed_pass; do
  ( python3 "$S/$s.py" > "$L/$s.txt" 2>&1 ) & pids+=($!)
done
( python3 "$S/robust_pass.py" work/vision "$A/robust_cells.csv" > "$L/robust_pass.txt" 2>&1 ) & pids+=($!)
fail=0; for p in "${pids[@]}"; do wait $p || fail=1; done
[ $fail = 0 ] || { echo "a corpus pass failed; see $L"; exit 1; }

mkdir -p data/eurostat
[ -s data/eurostat/demo_r_magec3.json ] || curl -s -m 300 -o data/eurostat/demo_r_magec3.json \
  "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_r_magec3?format=JSON&lang=EN&sex=T&age=TOTAL&unit=NR&geoLevel=nuts3"

echo "== tables and figures"
for s in analyse_trends analyse_comovement decompose_fixed analyse_authorship analyse_relation decompose_producer analyse_joint private_funeral_pass draw_symbols draw_composition draw_relation; do
  python3 "$S/$s.py" > "$L/$s.txt" 2>&1
done
python3 "$S/paper_numbers.py" "$A" "$L/paper_numbers.json" "$F/fig3_cohorts.png" > /dev/null
python3 "$S/relation_ci.py" "$A/relation_cells.csv" > "$L/relation_ci.txt" 2>&1
python3 "$S/validation_tables.py" "$A/publisher_year_panel.csv" work/training/eval_handcoded_oof.csv \
  data/validation/validation_labels.csv work/training/strata_crops.csv "$L/validation_tables.json" > /dev/null
python3 "$S/dedup_check.py" work/vision data/dedup/members.csv > "$L/dedup_check.txt" 2>&1
python3 "$S/graphic_area.py" "$A/graphic_area.csv" > "$L/graphic_area.txt" 2>&1
echo "done"
