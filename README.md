# APDFlow

**From CoIP hits to AlphaPulldown-validated interactions — an automated pipeline.**

A scripted workflow that takes a list of UniProt IDs coming out of a
co-immunoprecipitation (CoIP) experiment and drives the whole
computational validation pipeline:

```
UniProt IDs  →  AlphaFold3 / UniProt TM  →  Chainsaw domain boundaries
             →  AlphaPulldown  →  ranked interaction candidates
```

It wraps four external tools — **UniProt REST API**, **AlphaFold3**,
**[Chainsaw](https://github.com/JudeWells/chainsaw)**, and
**[AlphaPulldown](https://github.com/KosinskiLab/AlphaPulldown)** — into
three reproducible phases with one-script-per-step.

## Why two routes in Phase 1?

Chainsaw segments a predicted structure into domains, but it has no
knowledge of membrane topology. When the prey is a membrane protein and
you specifically care about its TM span, running the full AF3+Chainsaw
pipeline on it is slow *and* can produce biologically awkward cuts.

APDFlow therefore offers two paths to produce the domain TSVs:

- **Route A** (general proteins): download sequence → AlphaFold3 predict →
  Chainsaw domain segmentation.
- **Route B** (membrane shortcut): read the transmembrane annotations
  directly from UniProt and synthesize a Chainsaw-format TSV.

Both produce the same downstream artefact, and they can be mixed per
protein. See [`docs/routing_strategy.md`](docs/routing_strategy.md).

## Pipeline at a glance

```
Phase 1 — input prep  →  Phase 2 — APD setup  →  AlphaPulldown  →  Phase 3 — analysis
```

Full diagram: [`docs/pipeline_overview.md`](docs/pipeline_overview.md).

## Repository layout

```
apdflow/
├── README.md
├── LICENSE
├── requirements.txt
├── docs/
│   ├── pipeline_overview.md          # full pipeline diagram + narrative
│   ├── routing_strategy.md           # when to use Route A vs B
│   ├── alphafold3_commands.md        # AF3 single- and multi-GPU commands
│   └── alphapulldown_commands.md     # AlphaPulldown commands (features + predict)
├── phase1_input_prep/
│   ├── shared/
│   │   ├── 01_download_fastas.py
│   │   └── 02_download_jsons.py
│   ├── route_a_chainsaw/
│   │   ├── 01_prepare_af3_input.py
│   │   ├── 02_check_af3_outputs.py
│   │   ├── 03_collect_cifs.py
│   │   └── 04_run_chainsaw.sh
│   └── route_b_uniprot_tm/
│       ├── 01_extract_tm_ranges.py
│       ├── 02_make_chainsaw_tsvs.py
│       └── 03_copy_selected_fastas.py
├── phase2_apd_setup/
│   ├── 01_extract_domain_fastas.py
│   ├── 02_make_preys_all.py
│   ├── 03_make_protein_lists.py
│   └── 04_check_missing_domains.py
├── phase3_analysis/
│   ├── 01_check_chopping.py
│   ├── 02_plot_iptm_distribution.py
│   ├── 03_summary_iptm_crossgroup.py
│   └── 04_make_results_csv.py
└── examples/
    └── example_ids.xlsx              # 5 UniProt IDs for smoke-testing
```

Every script is runnable standalone with `-h/--help` showing its CLI.

## Quick start

```bash
git clone https://github.com/cjrkljfsjiv-netizen/APDFlow.git
cd APDFlow
pip install -r requirements.txt

# Phase 1 (shared): download FASTAs for your CoIP hit list
python phase1_input_prep/shared/01_download_fastas.py \
    -i examples/example_ids.xlsx -c 0 -o fastas --combined preys_all.fasta

# Phase 1 Route B (membrane shortcut): query UniProt for TM ranges
python phase1_input_prep/route_b_uniprot_tm/01_extract_tm_ranges.py \
    -i examples/example_ids.xlsx -c Protein_ID -o . -p tm

# Phase 1 Route B: synthesize Chainsaw TSVs
python phase1_input_prep/route_b_uniprot_tm/02_make_chainsaw_tsvs.py \
    -i tm_ranges.xlsx -o preysdomains

# Phase 2: chop, merge, list, QC
python phase2_apd_setup/01_extract_domain_fastas.py -r fastas -t preysdomains -o preys
python phase2_apd_setup/02_make_preys_all.py -i preys
python phase2_apd_setup/03_make_protein_lists.py --bait-dir bait --prey-dir preys --split 4
python phase2_apd_setup/04_check_missing_domains.py

# ---- run AlphaPulldown externally (see docs/alphapulldown_commands.md) ----

# Phase 3: analyze
python phase3_analysis/01_check_chopping.py
python phase3_analysis/02_plot_iptm_distribution.py
python phase3_analysis/04_make_results_csv.py -o ranked_interactions.csv
```

## Requirements

- Python 3.8+
- `pandas`, `requests`, `tqdm`, `openpyxl`, `matplotlib`
- External (not installed by `requirements.txt`):
  - [AlphaFold3](https://github.com/google-deepmind/alphafold3) (only Route A)
  - [Chainsaw](https://github.com/JudeWells/chainsaw) (only Route A)
  - [AlphaPulldown](https://github.com/KosinskiLab/AlphaPulldown)

## License

MIT — see [`LICENSE`](LICENSE).
