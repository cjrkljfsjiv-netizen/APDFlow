#!/usr/bin/env python3
"""
Verify that every chopping region in the Chainsaw TSVs has a matching
domain FASTA in the prey directory.

Scans all TSVs in --tsv-dir, expands each 'chopping' string into individual
regions, and checks that `{prefix}_{start}-{end}.fasta` exists in --prey-dir.
Reports any missing files so step 01 can be re-run if needed.
"""

import argparse
import sys
from pathlib import Path


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("-t", "--tsv-dir", default="preysdomains",
                    help="Directory of Chainsaw TSVs (default: preysdomains)")
    ap.add_argument("-p", "--prey-dir", default="preys",
                    help="Directory of prey domain FASTAs (default: preys)")
    return ap.parse_args()


def main():
    args = parse_args()
    tsv_dir = Path(args.tsv_dir)
    prey_dir = Path(args.prey_dir)
    if not tsv_dir.is_dir():
        sys.exit(f"Error: tsv directory '{tsv_dir}' not found.")

    missing, checked, expected = [], 0, 0

    for tsv in sorted(tsv_dir.glob("*.tsv")):
        prefix = tsv.stem.split("_")[0]
        with open(tsv) as f:
            header = f.readline().strip().split("\t")
            if "chopping" not in header:
                print(f"[SKIP] {tsv.name}: no 'chopping' column")
                continue
            idx = header.index("chopping")

            for line in f:
                cols = line.strip().split("\t")
                if len(cols) <= idx:
                    continue
                chop = cols[idx].strip()
                if not chop:
                    continue

                for block in chop.split(","):
                    for region in block.split("_"):
                        if "-" not in region:
                            continue
                        start, end = region.split("-")
                        expected += 1
                        name = f"{prefix}_{start}-{end}.fasta"
                        if not (prey_dir / name).exists():
                            missing.append(name)
                        checked += 1

    print("\n--- QC report ---")
    print(f"Regions scanned:  {checked}")
    print(f"Regions expected: {expected}")
    print(f"Missing FASTAs:   {len(missing)}")
    if missing:
        print("\nMissing:")
        for name in missing:
            print(" -", name)
    else:
        print("\nAll chopping regions have corresponding FASTA files.")


if __name__ == "__main__":
    main()
