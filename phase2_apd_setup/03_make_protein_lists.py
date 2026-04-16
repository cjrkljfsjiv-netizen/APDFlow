#!/usr/bin/env python3
"""
Build the two protein_list*.txt files that AlphaPulldown expects.

AlphaPulldown's pulldown mode takes two lists: one for baits and one for
preys. This script scans `bait/` and `preys/` directories and writes one
protein name per line (the FASTA basename without extension).

If you want to split preys across multiple GPUs, pass --split N and get
protein_list2.txt ... protein_list{N+1}.txt with roughly equal chunks.
"""

import argparse
import sys
from pathlib import Path


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bait-dir", default="bait",
                    help="Directory of bait FASTAs (default: bait)")
    ap.add_argument("--prey-dir", default="preys",
                    help="Directory of prey FASTAs (default: preys)")
    ap.add_argument("--split", type=int, default=1,
                    help="Split preys into N lists for multi-GPU parallel runs (default: 1)")
    return ap.parse_args()


def names_in(d):
    """Return sorted list of FASTA basenames (no extension) in a directory."""
    return sorted(
        p.stem for p in Path(d).glob("*.fasta")
        if p.name != "preys_all.fasta"
    )


def write_list(path, names):
    path.write_text("\n".join(names) + "\n")
    print(f"Wrote {path}: {len(names)} entries")


def main():
    args = parse_args()

    bait_names = names_in(args.bait_dir)
    prey_names = names_in(args.prey_dir)

    if not bait_names:
        sys.exit(f"Error: no FASTA files found in {args.bait_dir}.")
    if not prey_names:
        sys.exit(f"Error: no FASTA files found in {args.prey_dir}.")

    # protein_list1.txt = baits
    write_list(Path("protein_list1.txt"), bait_names)

    # protein_list2..N+1.txt = preys (optionally split)
    if args.split <= 1:
        write_list(Path("protein_list2.txt"), prey_names)
    else:
        chunks = [prey_names[i::args.split] for i in range(args.split)]
        for i, chunk in enumerate(chunks, start=2):
            write_list(Path(f"protein_list{i}.txt"), chunk)

    print("\nExample AlphaPulldown pulldown command:")
    print("  python run_multimer_jobs.py \\")
    print("    --mode=pulldown \\")
    print("    --monomer_objects_dir=features \\")
    print("    --protein_lists=protein_list1.txt,protein_list2.txt \\")
    print("    --output_path=results \\")
    print("    --data_dir=<alphafold_data_dir> \\")
    print("    --model_preset=multimer \\")
    print("    --num_predictions_per_model=1 \\")
    print("    --use_gpu_relax=True")


if __name__ == "__main__":
    main()
