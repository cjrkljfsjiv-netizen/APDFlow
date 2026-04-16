#!/usr/bin/env python3
"""
Copy only the FASTA files corresponding to proteins with a successful TM range.

Given the TM-ranges Excel (output of 01_extract_tm_ranges.py) and a source
directory of FASTA files, copies each matching `{Protein_ID}.fasta` into a
destination directory, reporting successes and missing files.
"""

import argparse
import os
import shutil
import sys

import pandas as pd


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("-i", "--input-excel", required=True,
                    help="TM-ranges Excel (first column = Protein_ID)")
    ap.add_argument("-s", "--source-dir", required=True,
                    help="Source FASTA directory")
    ap.add_argument("-o", "--output-dir", default="fasta_tm_selected",
                    help="Output directory (default: fasta_tm_selected)")
    return ap.parse_args()


def main():
    args = parse_args()
    if not os.path.isfile(args.input_excel):
        sys.exit(f"Error: '{args.input_excel}' not found.")
    if not os.path.isdir(args.source_dir):
        sys.exit(f"Error: source dir '{args.source_dir}' not found.")
    os.makedirs(args.output_dir, exist_ok=True)

    df = pd.read_excel(args.input_excel)
    ids = df.iloc[:, 0].dropna().astype(str).str.strip().tolist()
    print(f"Target IDs: {len(ids)}")

    ok, missing = 0, []
    for pid in ids:
        src = os.path.join(args.source_dir, f"{pid}.fasta")
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(args.output_dir, f"{pid}.fasta"))
            ok += 1
        else:
            missing.append(f"{pid}.fasta")

    print(f"\nDone. Copied: {ok}  Missing: {len(missing)}")
    if missing:
        preview = missing[:10]
        print("Missing files (up to 10 shown):")
        for m in preview:
            print(" -", m)
        if len(missing) > 10:
            print(f"  ... and {len(missing) - 10} more")
    print(f"Destination: {args.output_dir}/")


if __name__ == "__main__":
    main()
