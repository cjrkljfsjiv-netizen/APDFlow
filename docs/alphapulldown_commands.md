# Running AlphaPulldown

AlphaPulldown runs outside `APDFlow`: Phase 2 prepares all the inputs
(`features/`, `protein_list*.txt`, `preys_all.fasta`), then these commands
consume them and write `results_gpu*/`. After the runs finish, return to
Phase 3 for analysis.

Reference: https://github.com/KosinskiLab/AlphaPulldown

## Environment setup

```bash
conda activate AlphaPulldown
cd ~/AlphaPulldown-2.0.1
export PYTHONPATH=$PWD:$PWD/alphafold
export LD_LIBRARY_PATH=/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH
export XLA_FLAGS=--xla_gpu_force_compilation_parallelism=1
```

Quick sanity check:

```bash
python -c "import alphafold; print('alphafold at', alphafold.__file__)"
python -c "from alphafold.data import templates; print('alphafold.data.templates OK')"
```

## Step 1 — generate per-monomer features (CPU)

```bash
cd ~/path/to/apdrun

python ~/AlphaPulldown-2.0.1/alphapulldown/scripts/create_individual_features.py \
  --fasta_paths=bait/<bait>.fasta,preys/preys_all.fasta \
  --data_dir=~/alphafold2 \
  --output_dir=features \
  --max_template_date=2050-01-01 \
  --use_mmseqs2=True
```

If you have multiple baits, pass them comma-separated in `--fasta_paths`.

### Rename pickles to just the UniProt ID (optional cleanup)

```bash
cd features
for f in *.pkl; do
  id=$(echo "$f" | cut -d'_' -f2)
  mv "$f" "${id}.pkl"
done
```

## Step 2 — predict complexes (GPU), 4-way parallel

Assumes `protein_list1.txt` = bait, `protein_list2..5.txt` = prey chunks
produced by `phase2_apd_setup/03_make_protein_lists.py --split 4`.

```bash
cd ~/path/to/apdrun

for i in 0 1 2 3; do
  list_idx=$((i + 2))
  CUDA_VISIBLE_DEVICES=$i python \
    ~/AlphaPulldown-2.0.1/alphapulldown/scripts/run_multimer_jobs.py \
    --mode=pulldown \
    --monomer_objects_dir=features \
    --protein_lists=protein_list1.txt,protein_list${list_idx}.txt \
    --output_path=results_gpu${i} \
    --data_dir=~/alphafold2 \
    --model_preset=multimer \
    --num_predictions_per_model=1 \
    --use_gpu_relax=True \
    > logs_gpu${i}.txt 2>&1 &
done

echo "Launched 4 GPU jobs. Monitor with 'watch -n 5 nvidia-smi'."
```

## Step 3 — post-hoc analysis

```bash
cd results_gpu0
create_notebook.py --cutoff=10 --output_dir=.
jupyter-lab output.ipynb
```

Or for a tabular summary:

```bash
singularity exec --bind $(pwd):/mnt fold_analysis.sif \
  run_get_good_pae.sh --output_dir=/mnt --cutoff=10
# produces predictions_with_good_interpae.csv
```

For the `APDFlow` analysis path, continue to `phase3_analysis/` instead.

## GPU sanity check (useful when a node hasn't been rebooted recently)

```bash
python - <<'PY'
import jax, jaxlib, haiku, os
print(f"JAX: {jax.__version__} | JAXLIB: {jaxlib.__version__}")
print(f"Haiku: {haiku.__version__}")
print("CUDA_VISIBLE_DEVICES =", os.environ.get("CUDA_VISIBLE_DEVICES", "unset"))
try:
    devs = jax.devices()
    print(f"Detected {len(devs)} device(s):", *[d.device_kind for d in devs])
    import jax.numpy as jnp
    _ = jnp.dot(jnp.ones((256, 256)), jnp.ones((256, 256))).block_until_ready()
    print("GPU matmul OK")
except Exception as e:
    print("GPU check failed:", e)
PY

nvidia-smi --query-gpu=name,driver_version,memory.total \
  --format=csv,noheader,nounits | head -n 4
```
