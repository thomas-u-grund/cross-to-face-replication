#!/usr/bin/env python3
"""
Build a deduplicated master catalogue of scraped Traueranzeigen (death notices)
across all partner sites.

Identity key: (slug, year), where slug = last path segment of detail_url
(lowercased). This is the finest-grained identifier available in the
catalogues (no exact publish date or notice text was captured, only the
year bucket and the URL).

Within a (slug, year) cluster:
  - rows from the SAME publisher are exact re-crawl duplicates -> collapsed
  - rows from DIFFERENT publishers are treated as the same notice mirrored
    across partner sites (trauer.de network) -> collapsed to one canonical
    record, other publishers kept as mirrors for traceability

Output:
  data/catalogues/_master_deduplicated.csv  - one row per unique (slug, year)
  data/catalogues/_duplicate_clusters.csv   - only clusters seen on >1 publisher
"""
import glob
import pandas as pd

BASE = "."
CATALOGUES = f"{BASE}/data/catalogues"

files = glob.glob(f"{CATALOGUES}/*/*/detail_urls_*.csv")
print(f"Reading {len(files)} catalogue files...")

frames = []
empty_files = []
for fp in files:
    try:
        df = pd.read_csv(
            fp,
            usecols=["publisher_id", "year", "detail_url", "discovered_at"],
            dtype={"publisher_id": "category", "year": "int32", "detail_url": "string", "discovered_at": "string"},
        )
    except pd.errors.EmptyDataError:
        empty_files.append(fp)
        continue
    frames.append(df)

if empty_files:
    print(f"Skipped {len(empty_files)} empty catalogue files, e.g. {empty_files[:3]}")

all_df = pd.concat(frames, ignore_index=True)
del frames
print(f"Total raw rows: {len(all_df):,}")

all_df["slug"] = all_df["detail_url"].str.rstrip("/").str.rsplit("/", n=1).str[-1].str.lower()

# Drop exact same-publisher re-crawl duplicates first
before = len(all_df)
all_df = all_df.drop_duplicates(subset=["publisher_id", "slug", "year"])
print(f"After dropping same-publisher re-crawl duplicates: {len(all_df):,} (removed {before - len(all_df):,})")

# Group into (slug, year) clusters across publishers
grouped = (
    all_df.sort_values("discovered_at")
    .groupby(["slug", "year"], observed=True, sort=False)
    .agg(
        n_mirrors=("publisher_id", "nunique"),
        publishers=("publisher_id", lambda s: ";".join(sorted(set(s)))),
        canonical_publisher=("publisher_id", "first"),
        canonical_url=("detail_url", "first"),
        all_urls=("detail_url", lambda s: ";".join(sorted(set(s)))),
    )
    .reset_index()
)

print(f"Unique (slug, year) notices: {len(grouped):,}")

dupe_clusters = grouped[grouped["n_mirrors"] > 1]
print(f"Clusters mirrored on >1 site: {len(dupe_clusters):,}")
excess_rows = int((dupe_clusters["n_mirrors"] - 1).sum())
print(f"Excess rows attributable to cross-site mirroring: {excess_rows:,}")

out_master = f"{CATALOGUES}/_master_deduplicated.csv"
out_dupes = f"{CATALOGUES}/_duplicate_clusters.csv"
grouped.to_csv(out_master, index=False)
dupe_clusters.to_csv(out_dupes, index=False)

print(f"\nWrote: {out_master}")
print(f"Wrote: {out_dupes}")

print("\n=== Reduction summary ===")
raw_total = before
unique_total = len(grouped)
print(f"Raw scraped rows (all sites, all years):        {raw_total:,}")
print(f"Unique (slug, year) notices after dedup:         {unique_total:,}")
print(f"Reduction:                                       {raw_total - unique_total:,} ({(raw_total - unique_total) / raw_total:.1%})")
