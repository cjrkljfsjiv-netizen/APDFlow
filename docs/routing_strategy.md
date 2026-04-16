# Route A vs Route B: which path to take?

Phase 1 gives you two ways to produce the domain annotations that
AlphaPulldown needs. They exist because Chainsaw (a domain-segmentation
neural network run on a predicted structure) is accurate in general but
has no prior knowledge of membrane topology. For membrane proteins we
often care specifically about the TM region, and UniProt already has that
information curated.

## Route A — AlphaFold3 + Chainsaw

Path: `phase1_input_prep/route_a_chainsaw/`

```
UniProt ID → download FASTA/JSON → AF3 predict → collect CIFs → Chainsaw
```

**Use when:**
- The prey is a globular / multi-domain soluble protein.
- You want unbiased structural domain boundaries.
- You have GPU time for AF3 predictions.

**Cost:** ~30 min – several hours per prey (AF3), then ~seconds (Chainsaw).

## Route B — UniProt TM annotation

Path: `phase1_input_prep/route_b_uniprot_tm/`

```
UniProt ID → read UniProt TM features → synthesize Chainsaw-format TSV
```

**Use when:**
- The prey is a membrane protein and you specifically want the TM region,
  not the soluble domains.
- You want to skip AF3 entirely for these preys.
- Chainsaw would have cut the TM span in a way that does not match the
  biology you care about (e.g. it would treat the TM bundle as several
  domains, but you want it as one).

**Cost:** seconds per prey. No GPU required.

## Mixing both routes

Nothing prevents running Route A on some preys and Route B on others —
both produce Chainsaw-format TSVs that end up in the same `preysdomains/`
directory that Phase 2 consumes. Split your protein list into "membrane"
and "non-membrane" up front (e.g. by TM count in UniProt) and run each
route on its subset.
