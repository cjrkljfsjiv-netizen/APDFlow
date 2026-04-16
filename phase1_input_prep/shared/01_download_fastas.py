#!/usr/bin/env python3
"""
Download FASTA sequences from UniProt for a list of UniProt IDs.

Reads UniProt IDs from a column of an Excel file, queries the UniProt REST API
for each ID, and saves one cleaned FASTA per ID (header reduced to just the
accession). Also writes a combined FASTA containing all successful downloads.
"""

import argparse
import os
import sys

import pandas as pd
import requests
from tqdm import tqdm


UNIPROT_FASTA_URL = "https://rest.uniprot.org/uniprotkb/{}.fasta"


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("-i", "--excel", required=True,
                    help="Input Excel file containing UniProt IDs")
    ap.add_argument("-c", "--id-column", type=int, default=0,
                    help="0-based column index of UniProt IDs (default: 0)")
    ap.add_argument("-o", "--output-dir", default="fastas",
                    help="Output directory for per-ID FASTA files (default: fastas)")
    ap.add_argument("--combined", default="preys_all.fasta",
                    help="Combined output FASTA path (default: preys_all.fasta)")
    ap.add_argument("--max-retry", type=int, default=3)
    ap.add_argument("--timeout", type=int, default=15)
    return ap.parse_args()


def clean_header(fasta_text, fallback_id):
    """Replace UniProt's long header with a plain ">{accession}" header."""
    lines = fasta_text.strip().splitlines()
    if lines and lines[0].startswith(">"):
        parts = lines[0].split("|")
        short_id = parts[1] if len(parts) >= 2 else fallback_id
        lines[0] = f">{short_id}"
    return "\n".join(lines)


def fetch_fasta(uid, max_retry, timeout):
    """Download and return cleaned FASTA text, or None on failure."""
    for _ in range(max_retry):
        try:
            r = requests.get(UNIPROT_FASTA_URL.format(uid), timeout=timeout)
            if r.status_code == 200 and r.text.startswith(">"):
                return clean_header(r.text, uid)
        except requests.RequestException:
            continue
    return None


def main():
    args = parse_args()

    if not os.path.isfile(args.excel):
        sys.exit(f"Error: Excel file '{args.excel}' not found.")

    df = pd.read_excel(args.excel)
    ids = df.iloc[:, args.id_column].dropna().astype(str).str.strip().unique()
    os.makedirs(args.output_dir, exist_ok=True)

    print(f"Detected {len(ids)} UniProt IDs. Starting download...")

    combined, failed = [], []

    for uid in tqdm(ids):
        fasta_path = os.path.join(args.output_dir, f"{uid}.fasta")

        # Skip if already downloaded; just include in combined output
        if os.path.exists(fasta_path):
            with open(fasta_path) as f:
                combined.append(f.read())
            continue

        fasta_text = fetch_fasta(uid, args.max_retry, args.timeout)
        if fasta_text:
            with open(fasta_path, "w") as f:
                f.write(fasta_text)
            combined.append(fasta_text)
        else:
            failed.append(uid)

    with open(args.combined, "w") as f:
        f.write("\n".join(combined))

    print(f"\nDone. Success: {len(ids) - len(failed)}  Failed: {len(failed)}")
    if failed:
        print("Failed IDs:")
        for uid in failed:
            print("  -", uid)
    print(f"Per-ID FASTA: {args.output_dir}/")
    print(f"Combined:     {args.combined}")


if __name__ == "__main__":
    main()
