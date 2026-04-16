#!/usr/bin/env python3
"""
Slice raw prey FASTAs into domain-level FASTAs using Chainsaw TSVs.

For every TSV in --tsv-dir, find the matching raw FASTA by filename prefix
(stem up to the first underscore), parse the `chopping` column (e.g.
"42-157,161-221,310-433_222-304"), and emit one FASTA per chopping region
named `{prefix}_{start}-{end}.fasta` into --out-dir.

Chopping grammar:
  - Comma ',' separates non-overlapping domains.
  - Underscore '_' separates discontinuous segments belonging to the same
    domain; each such segment is still written out as an independent FASTA.
"""

import argparse
import sys
from pathlib import Path


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-r", "--raw-dir", default="rawfasta",
                    help="Directory of full-length prey FASTAs (default: rawfasta)")
    ap.add_argument("-t", "--tsv-dir", default="preysdomains",
                    help="Directory of Chainsaw TSVs (default: preysdomains)")
    ap.add_argument("-o", "--out-dir", default="preys",
                    help="Output directory for domain FASTAs (default: preys)")
    return ap.parse_args()


def write_fasta(path, header, seq, wrap=80):
    with open(path, "w") as f:
        f.write(f">{header}\n")
        for i in range(0, len(seq), wrap):
            f.write(seq[i:i + wrap] + "\n")


def parse_regions(chop_str):
    """Yield (start, end) integer pairs from a chopping string."""
    for block in chop_str.split(","):
        for region in block.split("_"):
            if "-" not in region:
                continue
            try:
                start, end = map(int, region.split("-"))
                yield start, end
            except ValueError:
                continue


def main():
    args = parse_args()
    raw_dir = Path(args.raw_dir)
    tsv_dir = Path(args.tsv_dir)
    out_dir = Path(args.out_dir)

    if not tsv_dir.is_dir():
        sys.exit(f"Error: tsv directory '{tsv_dir}' not found.")
    if not raw_dir.is_dir():
        sys.exit(f"Error: raw FASTA directory '{raw_dir}' not found.")
    out_dir.mkdir(parents=True, exist_ok=True)

    report = []

    for tsv_file in sorted(tsv_dir.glob("*.tsv")):
        prefix = tsv_file.stem.split("_")[0]
        fasta_file = raw_dir / f"{prefix}.fasta"
        if not fasta_file.exists():
            report.append(f"[MISS] {prefix}: no matching FASTA")
            continue

        with open(fasta_file) as f:
            lines = [ln.strip() for ln in f if ln.strip()]
        seq = "".join(lines[1:])

        ok_count, fail_count = 0, 0
        with open(tsv_file) as f:
            header = f.readline().strip().split("\t")
            if "chopping" not in header:
                report.append(f"[SKIP] {tsv_file.name}: no 'chopping' column")
                continue
            chop_idx = header.index("chopping")

            for line in f:
                parts = line.strip().split("\t")
                if len(parts) <= chop_idx:
                    fail_count += 1
                    continue
                chop_str = parts[chop_idx].strip()
                if not chop_str:
                    continue

                for start, end in parse_regions(chop_str):
                    sub = seq[start - 1:end]
                    if not sub:
                        fail_count += 1
                        continue
                    name = f"{prefix}_{start}-{end}"
                    write_fasta(out_dir / f"{name}.fasta", name, sub)
                    ok_count += 1

        report.append(f"[OK]  {prefix}: {ok_count} fragments ({fail_count} failed)")

    print("\n--- Extraction report ---")
    for line in report:
        print(line)
    print(f"\nOutput: {out_dir}/")


if __name__ == "__main__":
    main()
