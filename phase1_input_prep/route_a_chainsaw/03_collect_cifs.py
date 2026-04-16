#!/usr/bin/env python3
"""
Collect AlphaFold3 predicted CIF files into a single flat directory.

AF3 writes `{entry}_model.cif` inside each per-entry subdirectory of
`af_output/`. This script copies every `{entry}_model.cif` into a single
destination, renaming to `{entry}.cif` so the output directory can be
fed directly into downstream tools like Chainsaw.
"""

import argparse
import os
import shutil
import sys


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("-s", "--af-output-dir", default="af_output",
                    help="AF3 output directory (default: af_output)")
    ap.add_argument("-d", "--dest-dir", default="all_cif",
                    help="Destination directory for collected CIFs (default: all_cif)")
    return ap.parse_args()


def main():
    args = parse_args()
    if not os.path.isdir(args.af_output_dir):
        sys.exit(f"Error: '{args.af_output_dir}' not found.")
    os.makedirs(args.dest_dir, exist_ok=True)

    copied, missing = 0, []
    for entry in sorted(os.listdir(args.af_output_dir)):
        folder = os.path.join(args.af_output_dir, entry)
        if not os.path.isdir(folder):
            continue
        src = os.path.join(folder, f"{entry}_model.cif")
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(args.dest_dir, f"{entry}.cif"))
            print(f"[COPIED]  {entry}")
            copied += 1
        else:
            print(f"[MISSING] {entry}")
            missing.append(entry)

    print("\n--- Summary ---")
    print(f"Total:   {copied + len(missing)}")
    print(f"Copied:  {copied}")
    print(f"Missing: {len(missing)}")
    print(f"Destination: {args.dest_dir}/")


if __name__ == "__main__":
    main()
