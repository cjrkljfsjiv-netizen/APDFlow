#!/usr/bin/env python3
"""
Merge AlphaPulldown ipTM results from multiple GPU run folders into one CSV.

Walks every directory matching --results-glob, reads each pair's
ranking_debug.json, and builds a single table with columns:

    GPU, Fragment, Max_ipTM, iptm_0, iptm_1, ...

sorted by Max_ipTM descending. This is the table you hand off for picking
final interaction candidates.
"""

import argparse
import json
import sys
from pathlib import Path

import pandas as pd


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--results-glob", default="results_gpu*",
                    help="Glob pattern for result directories (default: results_gpu*)")
    ap.add_argument("-o", "--output", default="All_GPU_merged.csv",
                    help="Output CSV path (default: All_GPU_merged.csv)")
    return ap.parse_args()


def extract_scores(data):
    iptm = data.get("iptm")
    if isinstance(iptm, dict):
        return [iptm[k] for k in data.get("order", []) if k in iptm] or [0.0]
    if isinstance(iptm, (int, float)):
        return [iptm]
    return [0.0]


def main():
    args = parse_args()
    dirs = sorted(Path(".").glob(args.results_glob))
    if not dirs:
        sys.exit(f"No directories match pattern '{args.results_glob}'")

    rows = []
    for d in dirs:
        print(f"Processing {d.name} ...")
        for folder in sorted(d.glob("*_and_*")):
            jp = folder / "ranking_debug.json"
            if not jp.exists():
                continue
            try:
                with open(jp) as f:
                    data = json.load(f)
            except (OSError, json.JSONDecodeError) as e:
                print(f"  [SKIP] {jp}: {e}")
                continue

            scores = extract_scores(data)
            fragment = folder.name.split("_and_")[-1]
            row = {"GPU": d.name, "Fragment": fragment, "Max_ipTM": max(scores)}
            for i, s in enumerate(scores):
                row[f"iptm_{i}"] = s
            rows.append(row)

    if not rows:
        sys.exit("No ranking_debug.json files were readable.")

    df = pd.DataFrame(rows).sort_values("Max_ipTM", ascending=False)
    df.to_csv(args.output, index=False)
    print(f"\nDone. {len(df)} rows written to {args.output}")


if __name__ == "__main__":
    main()
