#!/usr/bin/env python3
"""Build the served county JSON: White non-Hispanic women aged 20-34 as a
percent of each county's total population (all ages, all races).

Both counts come from the Census Bureau's Vintage 2025 county characteristics
estimates (July 1, 2025): White-alone, non-Hispanic females in age groups
20-24, 25-29 and 30-34, over the county's total population. These are the
official population estimates, not a survey, so no small-county blending is
applied.

Puerto Rico is not in the county characteristics file, so its municipios are
null.

Usage:
    python3 scripts/build_wnh_women_dataset.py [--dry-run]
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SOURCE_URL = (
    "https://www2.census.gov/programs-surveys/popest/datasets/"
    "2020-2025/counties/asrh/cc-est2025-alldata.csv"
)
SOURCE = REPO_ROOT / "data" / "census_pep" / "raw-data" / "cc-est2025-alldata.csv"
ROSTER = REPO_ROOT / "app" / "data" / "US_county_percentages.json"
TARGET = REPO_ROOT / "app" / "data" / "US_county_wnh_women.json"

# YEAR code for the July 1, 2025 estimate in the 2020-2025 vintage.
ESTIMATE_YEAR = "7"
# AGEGRP codes: 0 = all ages, 5..7 = 20-24 .. 30-34.
TOTAL_GROUP = "0"
WOMEN_GROUPS = {"5", "6", "7"}


def download() -> None:
    SOURCE.parent.mkdir(parents=True, exist_ok=True)
    print(f"downloading {SOURCE_URL}")
    urllib.request.urlretrieve(SOURCE_URL, SOURCE)


def load_counts() -> dict[str, dict[str, int]]:
    """Total population and White NH women 20-34 per county."""
    counts: dict[str, dict[str, int]] = {}
    with SOURCE.open(newline="", encoding="latin-1") as fh:
        for row in csv.DictReader(fh):
            if row["YEAR"] != ESTIMATE_YEAR:
                continue
            c = counts.setdefault(row["STATE"] + row["COUNTY"], {"total": 0, "women": 0})
            age = row["AGEGRP"]
            if age == TOTAL_GROUP:
                c["total"] = int(row["TOT_POP"])
            elif age in WOMEN_GROUPS:
                c["women"] += int(row["NHWA_FEMALE"])
    return counts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if not SOURCE.exists():
        download()

    counts = load_counts()
    roster = json.loads(ROSTER.read_text())
    counties = []
    for entry in roster:
        geoid = entry["GEOID"]
        c = counts.get(geoid)
        pct = 100 * c["women"] / c["total"] if c and c["total"] else None
        counties.append(
            {
                "GEOID": geoid,
                "name": entry["name"],
                "total_pop": c["total"] if c else None,
                "wnh_women_20_34": c["women"] if c else None,
                "wnh_women_20_34_pct": round(pct, 2) if pct is not None else None,
            }
        )

    us_total = sum(c["total"] for c in counts.values())
    us_women = sum(c["women"] for c in counts.values())
    print(f"roster counties: {len(roster)}, source counties: {len(counts)}")
    print(f"US: {us_women:,} White NH women 20-34 of {us_total:,} = {100 * us_women / us_total:.2f}%")
    values = sorted(c["wnh_women_20_34_pct"] for c in counties if c["wnh_women_20_34_pct"] is not None)
    print(
        f"wnh_women_20_34_pct: {len(values)}/{len(counties)} populated, min {values[0]}, "
        f"median {values[len(values) // 2]}, max {values[-1]}"
    )
    ranked = sorted((c for c in counties if c["wnh_women_20_34_pct"] is not None), key=lambda c: c["wnh_women_20_34_pct"])
    for label, group in (("lowest", ranked[:5]), ("highest", ranked[-5:][::-1])):
        print(f"{label}: " + "; ".join(f"{c['name']} {c['wnh_women_20_34_pct']}%" for c in group))
    missing = [c["GEOID"] for c in counties if c["wnh_women_20_34_pct"] is None and not c["GEOID"].startswith("72")]
    print(f"non-PR counties missing: {missing}")
    unmatched = sorted(set(counts) - {e["GEOID"] for e in roster})
    print(f"source counties not in roster: {unmatched}")

    if args.dry_run:
        print("\ndry run - nothing written")
        return 0

    TARGET.write_text(json.dumps(counties))
    print(f"\nwrote {TARGET}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
