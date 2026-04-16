#!/usr/bin/env python3
"""
Summarize the chopping status across a directory of Chainsaw TSVs.

For every `*_domains.tsv` file (the typical Chainsaw output naming), count:
  - Fragment_Count : number of `start-end` regions found in 'chopping'
  - Null_Count     : number of rows whose 'chopping' contains no '-'
                     (i.e. the chain was not chopped)

Prints a per-file table plus a total.
"""

import argparse
import os
import sys

import pandas as pd


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("-d", "--tsv-dir", default="preysdomains",
                    help="Directory containing Chainsaw TSVs (default: preysdomains)")
    ap.add_argument("--suffix", default="domains.tsv",
                    help="Filename suffix to include (default: domains.tsv)")
    return ap.parse_args()


def analyze(directory, suffix):
    if not os.path.isdir(directory):
        sys.exit(f"Error: directory '{directory}' not found.")

    files = sorted(f for f in os.listdir(directory) if f.endswith(suffix))
    if not files:
        print(f"No files ending with '{suffix}' found in {directory}")
        return pd.DataFrame(columns=["File", "Fragment_Count", "Null_Count"])

    rows = []
    for fname in files:
        path = os.path.join(directory, fname)
        try:
            df = pd.read_csv(path, sep="\t", low_memory=False)
        except Exception as e:
            print(f"[ERROR] {fname}: {e}")
            rows.append({"File": fname, "Fragment_Count": "Error", "Null_Count": "Error"})
            continue

        if "chopping" not in df.columns:
            rows.append({"File": fname, "Fragment_Count": "N/A", "Null_Count": "N/A"})
            continue

        chopping = df["chopping"].astype(str).str.lower()
        dash_counts = chopping.str.count("-")
        rows.append({
            "File": fname,
            "Fragment_Count": int(dash_counts.sum()),
            "Null_Count": int((dash_counts == 0).sum()),
        })

    return pd.DataFrame(rows)


def main():
    args = parse_args()
    result = analyze(args.tsv_dir, args.suffix)

    if result.empty:
        return

    print("\nPer-file chopping status:")
    print(result.to_string(index=False))

    print("\n--- Totals ---")
    total_fragments = pd.to_numeric(result["Fragment_Count"], errors="coerce").sum()
    total_nulls = pd.to_numeric(result["Null_Count"], errors="coerce").sum()
    print(f"Files analyzed: {len(result)}")
    print(f"Fragments (rows with '-'):  {int(total_fragments)}")
    print(f"Null rows (no '-'):         {int(total_nulls)}")


if __name__ == "__main__":
    main()
