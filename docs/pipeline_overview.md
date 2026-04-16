# Pipeline overview

`APDFlow` automates the computational half of a wet/dry-lab workflow:

> **Given a CoIP experiment**, which of the hundreds of potential
> interactors pulled down are *actually* binding directly to the bait?

The pipeline wraps three external tools — UniProt, AlphaFold3, Chainsaw,
and AlphaPulldown — into three scripted phases.

```
                       ┌─────────────────────────────┐
                       │ CoIP hit list (UniProt IDs) │
                       └──────────────┬──────────────┘
                                      │
           ┌──────────────────────────▼───────────────────────────┐
           │ PHASE 1 — Input preparation                          │
           │                                                      │
           │   shared/                                            │
           │     01_download_fastas.py                            │
           │     02_download_jsons.py                             │
           │                                                      │
           │   route_a_chainsaw/   (AF3 + Chainsaw, general)      │
           │     01_prepare_af3_input.py                          │
           │     02_check_af3_outputs.py                          │
           │     03_collect_cifs.py                               │
           │     04_run_chainsaw.sh                               │
           │                                                      │
           │   route_b_uniprot_tm/ (TM shortcut, membrane only)   │
           │     01_extract_tm_ranges.py                          │
           │     02_make_chainsaw_tsvs.py                         │
           │     03_copy_selected_fastas.py                       │
           └──────────────────────┬───────────────────────────────┘
                                  │
                                  │   preysdomains/*.tsv
                                  │   rawfasta/*.fasta
                                  │
           ┌──────────────────────▼───────────────────────────────┐
           │ PHASE 2 — AlphaPulldown setup                        │
           │                                                      │
           │   01_extract_domain_fastas.py                        │
           │   02_make_preys_all.py                               │
           │   03_make_protein_lists.py                           │
           │   04_check_missing_domains.py                        │
           └──────────────────────┬───────────────────────────────┘
                                  │
                                  │   features/, protein_list*.txt,
                                  │   preys_all.fasta
                                  │
                                  ▼
                      AlphaPulldown (external, see docs)
                                  │
                                  │   results_gpu*/*_and_*/
                                  │
           ┌──────────────────────▼───────────────────────────────┐
           │ PHASE 3 — Results analysis                           │
           │                                                      │
           │   01_check_chopping.py                               │
           │   02_plot_iptm_distribution.py                       │
           │   03_summary_iptm_crossgroup.py                      │
           │   04_make_results_csv.py                             │
           └──────────────────────┬───────────────────────────────┘
                                  │
                                  ▼
                   Ranked interaction candidates (CSV)
```

## Phase 1 — input preparation

Goal: turn a list of UniProt IDs into two artefacts
(1) one FASTA per prey, and
(2) one Chainsaw-format TSV per prey describing its domains.

Two parallel routes exist — pick one per protein based on its biology.
See [`routing_strategy.md`](routing_strategy.md) for when to choose
which.

## Phase 2 — AlphaPulldown setup

Goal: chop each prey FASTA by its Chainsaw TSV domains, merge into one
`preys_all.fasta`, and generate the `protein_list*.txt` files that
AlphaPulldown's pulldown mode requires. A QC step verifies every chopping
region has a FASTA.

The actual AlphaPulldown run happens outside `APDFlow`; see
[`alphapulldown_commands.md`](alphapulldown_commands.md).

## Phase 3 — results analysis

Goal: pull ipTM scores out of every AlphaPulldown run, summarize them,
visualize per-fragment score distributions, compare across conditions
(e.g. species or bait length), and emit a final merged CSV sorted by
max ipTM so the top candidates can be picked off for wet-lab validation.
