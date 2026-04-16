#!/usr/bin/env python3
"""
Download UniProt JSON records for a list of UniProt IDs.

Reads UniProt IDs from a column of an Excel file, queries the UniProt REST API
in JSON format, saves one JSON file per ID, and writes a combined JSON array
of all successful records.
"""

import argparse
import json
import os
import sys

import pandas as pd
import requests
from tqdm import tqdm


UNIPROT_JSON_URL = "https://rest.uniprot.org/uniprotkb/{}.json"


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("-i", "--excel", required=True,
                    help="Input Excel file containing UniProt IDs")
    ap.add_argument("-c", "--id-column", type=int, default=0,
                    help="0-based column index of UniProt IDs (default: 0)")
    ap.add_argument("-o", "--output-dir", default="jsons",
                    help="Output directory for per-ID JSON files (default: jsons)")
    ap.add_argument("--combined", default="preys_all.json",
                    help="Combined output JSON path (default: preys_all.json)")
    ap.add_argument("--max-retry", type=int, default=3)
    ap.add_argument("--timeout", type=int, default=15)
    return ap.parse_args()


def fetch_json(uid, max_retry, timeout):
    """
    Return (status, data):
      status ∈ {"ok", "not_found", "fail"}
      data   : dict on "ok", else None
    """
    for _ in range(max_retry):
        try:
            r = requests.get(UNIPROT_JSON_URL.format(uid), timeout=timeout)
            if r.status_code == 200:
                data = r.json()
                if "primaryAccession" in data:
                    return "ok", data
            elif r.status_code == 404:
                return "not_found", None
        except (requests.RequestException, json.JSONDecodeError):
            continue
    return "fail", None


def main():
    args = parse_args()

    if not os.path.isfile(args.excel):
        sys.exit(f"Error: Excel file '{args.excel}' not found.")

    df = pd.read_excel(args.excel)
    ids = df.iloc[:, args.id_column].dropna().astype(str).str.strip().unique()
    os.makedirs(args.output_dir, exist_ok=True)

    print(f"Detected {len(ids)} UniProt IDs. Starting JSON download...")

    combined, failed, not_found = [], [], []

    for uid in tqdm(ids):
        json_path = os.path.join(args.output_dir, f"{uid}.json")

        if os.path.exists(json_path):
            try:
                with open(json_path, encoding="utf-8") as f:
                    combined.append(json.load(f))
            except json.JSONDecodeError:
                failed.append(uid)
            continue

        status, data = fetch_json(uid, args.max_retry, args.timeout)
        if status == "ok":
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            combined.append(data)
        elif status == "not_found":
            not_found.append(uid)
        else:
            failed.append(uid)

    if combined:
        with open(args.combined, "w", encoding="utf-8") as f:
            json.dump(combined, f, indent=2, ensure_ascii=False)

    print(f"\nDone. Success: {len(combined)}  "
          f"Not found: {len(not_found)}  Failed: {len(failed)}")
    if failed:
        print("Failed IDs (network / parse errors):")
        for uid in failed:
            print("  -", uid)
    print(f"Per-ID JSON: {args.output_dir}/")
    if combined:
        print(f"Combined:    {args.combined}")


if __name__ == "__main__":
    main()
