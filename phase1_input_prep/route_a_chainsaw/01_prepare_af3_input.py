#!/usr/bin/env python3
"""
Convert UniProt JSON records to AlphaFold3 input JSON format.

For each source JSON, extract the amino-acid sequence and emit a
minimal AF3 input:

    {
      "sequences": [{"protein_chain_id": "A", "sequence": "..."}],
      "ligands": [],
      "nucleic_acids": []
    }

The sequence is searched recursively so this works with both raw UniProt
JSON dumps and already-partially-processed JSONs.
"""

import argparse
import json
import sys
from pathlib import Path


def extract_sequence(data):
    """Return the first amino-acid sequence string found anywhere in *data*."""
    if not isinstance(data, dict):
        return None
    if "sequence" in data:
        seq = data["sequence"]
        if isinstance(seq, dict):
            return seq.get("value")
        if isinstance(seq, str):
            return seq
    for v in data.values():
        if isinstance(v, dict):
            found = extract_sequence(v)
            if found:
                return found
    return None


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("-i", "--input-dir", default="jsons",
                    help="Directory of UniProt JSON files (default: jsons)")
    ap.add_argument("-o", "--output-dir", default="af3_input",
                    help="Directory for AF3-format JSONs (default: af3_input)")
    return ap.parse_args()


def main():
    args = parse_args()

    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)
    if not input_dir.is_dir():
        sys.exit(f"Error: input directory '{input_dir}' not found.")
    output_dir.mkdir(parents=True, exist_ok=True)

    ok, skipped, failed = 0, 0, 0
    for src in sorted(input_dir.glob("*.json")):
        try:
            with open(src) as f:
                data = json.load(f)
            seq = extract_sequence(data)
            if not seq:
                print(f"[SKIP] {src.name} (no sequence found)")
                skipped += 1
                continue
            af3 = {
                "sequences": [{"protein_chain_id": "A", "sequence": seq}],
                "ligands": [],
                "nucleic_acids": [],
            }
            with open(output_dir / src.name, "w") as out:
                json.dump(af3, out, indent=2)
            ok += 1
        except Exception as e:
            print(f"[FAIL] {src.name} ({e})")
            failed += 1

    print(f"\nDone. OK: {ok}  Skipped: {skipped}  Failed: {failed}")
    print(f"Output: {output_dir}/")


if __name__ == "__main__":
    main()
