#!/usr/bin/env python3
"""
Plot the ipTM score distribution of AlphaPulldown results.

For each result directory matching the given glob, reads every pair folder's
`ranking_debug.json`, extracts per-model ipTM scores, and produces one
scatter-plot figure: x = fragment index, blue = all scores, red = best score
per fragment, with a dashed reference line at ipTM = 0.8.

Use this to eyeball which fragments yielded confident complex predictions.
"""

import argparse
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results-glob", default="results_gpu*",
                    help="Glob pattern for result directories (default: results_gpu*)")
    ap.add_argument("-o", "--output-dir", default=".",
                    help="Directory to save figures (default: current dir)")
    ap.add_argument("--threshold", type=float, default=0.8,
                    help="Reference line / highlight threshold (default: 0.8)")
    ap.add_argument("--show", action="store_true",
                    help="Show plots interactively in addition to saving")
    return ap.parse_args()


def extract_scores(json_path):
    """Return a list of ipTM scores from one ranking_debug.json, or []."""
    try:
        with open(json_path) as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError):
        return []
    iptm = data.get("iptm")
    if isinstance(iptm, dict):
        return [iptm[k] for k in data.get("order", []) if k in iptm]
    if isinstance(iptm, (int, float)):
        return [iptm]
    return []


def collect(result_dir):
    """Return (fragment_names, list_of_score_lists) for one result folder."""
    pairs, iptms = [], []
    for folder in sorted(result_dir.glob("*_and_*")):
        scores = extract_scores(folder / "ranking_debug.json")
        if not scores:
            continue
        pairs.append(folder.name.split("_and_")[-1])
        iptms.append(scores)
    return pairs, iptms


def plot_one(pairs, iptms, title, threshold, out_path, show):
    """Scatter plot of ipTM scores: blue = all, red = max per fragment."""
    plt.figure(figsize=(18, 6))
    for i, scores in enumerate(iptms):
        plt.scatter([i] * len(scores), scores,
                    color="blue", s=30, alpha=0.6, edgecolors="black")
        plt.scatter(i, max(scores),
                    color="red", s=60, edgecolors="black", zorder=3)

    plt.axhline(threshold, color="green", linestyle="--",
                linewidth=1, alpha=0.7, label=f"ipTM = {threshold}")
    plt.xticks(range(len(pairs)), pairs, rotation=90, fontsize=7)
    plt.ylabel("ipTM score")
    plt.ylim(0, 1)
    plt.title(title)
    plt.legend(loc="upper right")
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    print(f"Saved {out_path}")
    if show:
        plt.show()
    plt.close()


def main():
    args = parse_args()
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    dirs = sorted(Path(".").glob(args.results_glob))
    if not dirs:
        sys.exit(f"No directories match pattern '{args.results_glob}'")

    for d in dirs:
        pairs, iptms = collect(d)
        if not pairs:
            print(f"[SKIP] {d.name}: no ranking_debug.json found")
            continue
        out_path = out_dir / f"iptm_{d.name}.png"
        plot_one(pairs, iptms, f"ipTM scores: {d.name}",
                 args.threshold, out_path, args.show)


if __name__ == "__main__":
    main()
