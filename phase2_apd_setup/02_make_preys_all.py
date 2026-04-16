#!/usr/bin/env python3
"""
Merge all prey domain FASTAs into a single combined FASTA.

AlphaPulldown accepts a multi-record FASTA for preys. This script walks the
prey directory (one FASTA per domain after step 01), and concatenates them
into a single file with unique headers.
"""

import argparse
import sys
from pathlib import Path


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("-i", "--prey-dir", default="preys",
                    help="Directory of per-domain prey FASTAs (default: preys)")
    ap.add_argument("-o", "--output", default=None,
                    help="Output combined FASTA path (default: <prey-dir>/preys_all.fasta)")
    return ap.parse_args()


def main():
    args = parse_args()
    prey_dir = Path(args.prey_dir)
    if not prey_dir.is_dir():
        sys.exit(f"Error: prey directory '{prey_dir}' not found.")

    output = Path(args.output) if args.output else prey_dir / "preys_all.fasta"

    # Skip an existing combined file in the same directory to avoid self-include
    fasta_files = sorted(
        p for p in prey_dir.glob("*.fasta") if p.resolve() != output.resolve()
    )
    if not fasta_files:
        sys.exit(f"Error: no FASTA files found in {prey_dir}.")

    with open(output, "w") as out:
        for fasta in fasta_files:
            content = fasta.read_text().strip()
            if not content:
                continue
            lines = content.splitlines()
            header = lines[0].lstrip(">")
            seq = "".join(lines[1:])
            out.write(f">{header}\n{seq}\n")

    print(f"Done. Merged {len(fasta_files)} FASTA files -> {output}")


if __name__ == "__main__":
    main()
