#!/usr/bin/env python3
"""
Extract transmembrane (TM) domain ranges from UniProt for a list of IDs.

For each UniProt ID, this script queries the UniProt REST API, finds all
features of type "Transmembrane", and records the span from the first TM
start to the last TM end as a single "domain" range.

This is the shortcut route for membrane proteins: instead of running
AlphaFold3 + Chainsaw, we use curated UniProt annotations directly.

Outputs three Excel files:
  - <prefix>_tm_ranges.xlsx : IDs with a valid TM range (feed to next step)
  - <prefix>_no_tm.xlsx     : IDs that have no TM features in UniProt
  - <prefix>_api_failed.xlsx: IDs whose UniProt query failed
"""

import argparse
import os
import sys
import time

import pandas as pd
import requests


UNIPROT_JSON_URL = "https://rest.uniprot.org/uniprotkb/{}.json"


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-i", "--excel", required=True,
                    help="Input Excel containing UniProt IDs")
    ap.add_argument("-c", "--id-column", default="Lead protein ID",
                    help="Column name for UniProt IDs (default: 'Lead protein ID')")
    ap.add_argument("-o", "--output-dir", default=".",
                    help="Output directory for the 3 Excel reports (default: .)")
    ap.add_argument("-p", "--prefix", default="tm",
                    help="Filename prefix for output Excels (default: tm)")
    ap.add_argument("--delay", type=float, default=0.1,
                    help="Delay in seconds between API calls (default: 0.1)")
    return ap.parse_args()


def fetch_uniprot(uid):
    """Return (success, data, base_id). Strips isoform suffix '-N'."""
    base_id = uid.split("-")[0]
    try:
        r = requests.get(UNIPROT_JSON_URL.format(base_id), timeout=15)
        if r.status_code == 200:
            return True, r.json(), base_id
    except requests.RequestException:
        pass
    return False, None, base_id


def extract_tm_range(data):
    """Return '<start>-<end>' spanning all TM features, or None if none."""
    starts, ends = [], []
    for feat in data.get("features", []):
        if feat.get("type") == "Transmembrane":
            try:
                starts.append(int(feat["location"]["start"]["value"]))
                ends.append(int(feat["location"]["end"]["value"]))
            except (KeyError, ValueError, TypeError):
                continue
    if not starts:
        return None
    return f"{min(starts)}-{max(ends)}"


def main():
    args = parse_args()
    if not os.path.isfile(args.excel):
        sys.exit(f"Error: Excel file '{args.excel}' not found.")
    os.makedirs(args.output_dir, exist_ok=True)

    df = pd.read_excel(args.excel)
    if args.id_column not in df.columns:
        sys.exit(f"Error: column '{args.id_column}' not found. "
                 f"Available: {list(df.columns)}")
    protein_ids = df[args.id_column].dropna().astype(str).tolist()
    print(f"Processing {len(protein_ids)} proteins...")

    results, no_tm, api_fail = [], [], []

    for idx, uid in enumerate(protein_ids, start=1):
        ok, data, used_id = fetch_uniprot(uid)
        if not ok:
            print(f"[API FAIL] {uid}")
            api_fail.append({"Original_ID": uid, "Base_ID": used_id})
            continue

        range_str = extract_tm_range(data)
        if range_str:
            print(f"[{idx}/{len(protein_ids)}] {uid} -> {range_str}")
            results.append({
                "Protein_ID": uid,
                "Base_ID": used_id,
                "TM_Range": range_str,
                "AlphaPulldown_Input": f"{used_id},{range_str}",
            })
        else:
            print(f"[{idx}/{len(protein_ids)}] {uid} -> no TM features")
            no_tm.append({"Original_ID": uid, "Base_ID": used_id})

        time.sleep(args.delay)

    # Write reports
    paths = {
        "tm_ranges":  os.path.join(args.output_dir, f"{args.prefix}_ranges.xlsx"),
        "no_tm":      os.path.join(args.output_dir, f"{args.prefix}_no_tm.xlsx"),
        "api_failed": os.path.join(args.output_dir, f"{args.prefix}_api_failed.xlsx"),
    }
    pd.DataFrame(results).to_excel(paths["tm_ranges"], index=False)
    pd.DataFrame(no_tm).to_excel(paths["no_tm"], index=False)
    pd.DataFrame(api_fail).to_excel(paths["api_failed"], index=False)

    print(f"\nDone. TM ranges: {len(results)}  No TM: {len(no_tm)}  API failed: {len(api_fail)}")
    for label, path in paths.items():
        print(f"  {label:<12}-> {path}")


if __name__ == "__main__":
    main()
