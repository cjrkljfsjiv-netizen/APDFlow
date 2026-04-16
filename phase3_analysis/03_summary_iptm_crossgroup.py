#!/usr/bin/env python3
"""
Compare ipTM scores across multiple AlphaPulldown runs (conditions).

Typical use case: the same preys were predicted against different baits
(e.g. Bear_Nterm / Bear_Full / Human_Nterm / Human_Full), one run per GPU.
This script:

  1. Loads ipTM scores from every condition.
  2. Drops prey fragments whose max ipTM is below --cutoff in ALL conditions.
  3. For each grouping pair (e.g. "Nterm": Bear_Nterm vs Human_Nterm),
     plots side-by-side ipTM scatter for the surviving fragments.

Groups are specified with --group arguments of the form:
  --group LABEL=RESULTS_DIR

And comparison pairs with --compare:
  --compare PLOT_TITLE=LABEL_A,LABEL_B

Example:
  python 03_summary_iptm_crossgroup.py \\
      --group Bear_Nterm=results_gpu0 --group Bear_Full=results_gpu1 \\
      --group Human_Nterm=results_gpu2 --group Human_Full=results_gpu3 \\
      --compare Nterm=Bear_Nterm,Human_Nterm \\
      --compare Full=Bear_Full,Human_Full \\
      --cutoff 0.6
"""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt


# High-contrast palette reused across comparison plots
COLOURS = {
    "a_all":  "#377eb8",  # blue
    "a_best": "#1b9e77",  # green
    "b_all":  "#ff7f00",  # orange
    "b_best": "#e41a1c",  # red
}


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--group", action="append", required=True,
                    metavar="LABEL=RESULTS_DIR",
                    help="Group label and its result directory (repeatable)")
    ap.add_argument("--compare", action="append", required=True,
                    metavar="TITLE=LABEL_A,LABEL_B",
                    help="Pair of groups to plot side-by-side (repeatable)")
    ap.add_argument("--cutoff", type=float, default=0.6,
                    help="Drop fragments with max ipTM <= cutoff in ALL groups (default: 0.6)")
    ap.add_argument("--threshold", type=float, default=0.8,
                    help="Reference line on plots (default: 0.8)")
    ap.add_argument("-o", "--output-dir", default=".",
                    help="Directory to save figures (default: current dir)")
    ap.add_argument("--show", action="store_true",
                    help="Show plots interactively in addition to saving")
    return ap.parse_args()


def load_scores(json_path):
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


def parse_group_spec(specs):
    groups = {}
    for spec in specs:
        if "=" not in spec:
            sys.exit(f"Bad --group value '{spec}' (expected LABEL=DIR)")
        label, path = spec.split("=", 1)
        groups[label.strip()] = Path(path.strip())
    return groups


def parse_compare_spec(specs, known_labels):
    pairs = []
    for spec in specs:
        if "=" not in spec or "," not in spec:
            sys.exit(f"Bad --compare value '{spec}' (expected TITLE=LABEL_A,LABEL_B)")
        title, labels = spec.split("=", 1)
        a, b = [x.strip() for x in labels.split(",", 1)]
        for lbl in (a, b):
            if lbl not in known_labels:
                sys.exit(f"--compare references unknown group '{lbl}'")
        pairs.append((title.strip(), a, b))
    return pairs


def aggregate(groups):
    """Return {fragment: {label: [scores, ...]}}."""
    agg = defaultdict(dict)
    for label, folder in groups.items():
        if not folder.is_dir():
            print(f"[SKIP] {label}: {folder} not found")
            continue
        print(f"Loading {label} from {folder}")
        for item in sorted(folder.glob("*_and_*")):
            fragment = item.name.split("_and_")[-1]
            scores = load_scores(item / "ranking_debug.json")
            if scores:
                agg[fragment][label] = scores
    return agg


def filter_low(agg, labels, cutoff):
    """Drop fragments whose max score is <= cutoff in EVERY known label."""
    keep = {}
    for frag, results in agg.items():
        max_scores = [max(results[lbl]) if lbl in results else float("inf")
                      for lbl in labels]
        if not all(score <= cutoff for score in max_scores):
            keep[frag] = results
    return keep


def plot_pair(title, label_a, label_b, data, threshold, out_path, show):
    fragments = sorted(
        f for f, res in data.items() if label_a in res or label_b in res
    )
    if not fragments:
        print(f"[SKIP] {title}: no fragments with data for either group")
        return

    plt.figure(figsize=(18, 6))
    for i, name in enumerate(fragments):
        res = data[name]
        if label_a in res:
            plt.scatter([i] * len(res[label_a]), res[label_a],
                        color=COLOURS["a_all"], s=30, alpha=0.5,
                        label=f"{label_a} scores" if i == 0 else None)
            plt.scatter(i, max(res[label_a]),
                        color=COLOURS["a_best"], s=60, edgecolors="black",
                        linewidth=1.5, zorder=3,
                        label=f"{label_a} best" if i == 0 else None)
        if label_b in res:
            plt.scatter([i] * len(res[label_b]), res[label_b],
                        color=COLOURS["b_all"], s=30, alpha=0.5,
                        label=f"{label_b} scores" if i == 0 else None)
            plt.scatter(i, max(res[label_b]),
                        color=COLOURS["b_best"], s=60, edgecolors="black",
                        linewidth=1.5, zorder=3,
                        label=f"{label_b} best" if i == 0 else None)

    plt.axhline(threshold, color="green", linestyle="--",
                linewidth=1.5, alpha=0.7, label=f"ipTM = {threshold}")
    plt.xticks(range(len(fragments)), fragments, rotation=90, fontsize=6)
    plt.ylabel("ipTM score")
    plt.ylim(0, 1)
    plt.title(f"ipTM comparison: {title}")

    # De-duplicate legend labels
    handles, labels = plt.gca().get_legend_handles_labels()
    uniq = dict(zip(labels, handles))
    plt.legend(uniq.values(), uniq.keys(), loc="upper right")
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

    groups = parse_group_spec(args.group)
    pairs = parse_compare_spec(args.compare, groups.keys())

    agg = aggregate(groups)
    print(f"\nLoaded {len(agg)} unique fragments")

    filtered = filter_low(agg, list(groups.keys()), args.cutoff)
    print(f"After cutoff ({args.cutoff}): {len(filtered)} fragments retained "
          f"({len(agg) - len(filtered)} dropped)")

    for title, a, b in pairs:
        out_path = out_dir / f"iptm_compare_{title}.png"
        plot_pair(title, a, b, filtered, args.threshold, out_path, args.show)


if __name__ == "__main__":
    main()
