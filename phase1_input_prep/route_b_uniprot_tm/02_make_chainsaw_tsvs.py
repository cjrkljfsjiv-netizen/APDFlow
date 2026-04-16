#!/usr/bin/env python3
"""
Generate Chainsaw-style TSV files from UniProt TM ranges.

AlphaPulldown accepts pre-computed domain boundaries in Chainsaw's TSV
format. For membrane proteins whose TM region we already know from UniProt,
we skip the AF3 + Chainsaw step and synthesize the TSV directly, treating
the whole TM span as a single domain.

Each output TSV contains a single row with the Chainsaw schema:
  chain_id, sequence_md5, nres, ndom, chopping, confidence, time_sec
"""

import argparse
import os
import sys

import pandas as pd


CHAINSAW_COLUMNS = [
    "chain_id", "sequence_md5", "nres", "ndom",
    "chopping", "confidence", "time_sec",
]


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("-i", "--input-excel", required=True,
                    help="Input Excel from 01_extract_tm_ranges.py "
                         "(must contain 'Protein_ID' and 'TM_Range')")
    ap.add_argument("-o", "--output-dir", default="chainsaw_outputs",
                    help="Output directory for TSVs (default: chainsaw_outputs)")
    return ap.parse_args()


def main():
    args = parse_args()
    if not os.path.isfile(args.input_excel):
        sys.exit(f"Error: '{args.input_excel}' not found.")
    os.makedirs(args.output_dir, exist_ok=True)

    df = pd.read_excel(args.input_excel)
    for col in ("Protein_ID", "TM_Range"):
        if col not in df.columns:
            sys.exit(f"Error: required column '{col}' missing from {args.input_excel}")

    print(f"Generating {len(df)} synthetic Chainsaw TSVs...")

    count = 0
    for _, row in df.iterrows():
        p_id = str(row["Protein_ID"])
        tm_range = str(row["TM_Range"])
        if pd.isna(p_id) or pd.isna(tm_range) or tm_range.lower() == "nan":
            continue

        record = {
            "chain_id": p_id,
            "sequence_md5": "tm_annotation_from_uniprot",
            "nres": 1000,            # placeholder; AlphaPulldown does not read this
            "ndom": 1,               # whole TM span treated as one domain
            "chopping": tm_range,
            "confidence": 1.0,
            "time_sec": 0.0,
        }
        out_path = os.path.join(args.output_dir, f"{p_id}.tsv")
        pd.DataFrame([record], columns=CHAINSAW_COLUMNS) \
            .to_csv(out_path, sep="\t", index=False)
        count += 1

    print(f"\nDone. Generated {count} TSV files in {args.output_dir}/")
    print("Pass this directory to AlphaPulldown as the precomputed domain path.")


if __name__ == "__main__":
    main()
