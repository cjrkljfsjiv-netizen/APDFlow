#!/usr/bin/env python3
"""
Check which AlphaFold3 runs completed successfully.

AF3 creates one subdirectory per protein under `af_output/`, and a successful
run produces `{entry}_model.cif` inside that subdirectory. This script reports
which entries have their model.cif and which are missing.
"""

import argparse
import os
import sys


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("-d", "--af-output-dir", default="af_output",
                    help="AF3 output directory (default: af_output)")
    return ap.parse_args()


def main():
    args = parse_args()
    if not os.path.isdir(args.af_output_dir):
        sys.exit(f"Error: '{args.af_output_dir}' not found.")

    ok, missing = [], []
    for entry in sorted(os.listdir(args.af_output_dir)):
        folder = os.path.join(args.af_output_dir, entry)
        if not os.path.isdir(folder):
            continue
        expected = os.path.join(folder, f"{entry}_model.cif")
        if os.path.isfile(expected):
            ok.append(entry)
            print(f"[OK]      {entry}")
        else:
            missing.append(entry)
            print(f"[MISSING] {entry}")

    print("\n--- Summary ---")
    print(f"Total folders: {len(ok) + len(missing)}")
    print(f"OK:            {len(ok)}")
    print(f"Missing:       {len(missing)}")
    if missing:
        print("\nMissing:")
        for m in missing:
            print("  -", m)


if __name__ == "__main__":
    main()
