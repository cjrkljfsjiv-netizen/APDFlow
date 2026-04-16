# Running AlphaFold3

AlphaFold3 prediction runs outside `APDFlow` — Phase 1 Route A prepares the
input JSONs (step `01_prepare_af3_input.py`), and these commands feed them
into AlphaFold3. Save the resulting `af_output/` directory, then come back
to step `02_check_af3_outputs.py`.

## Single-GPU: run all inputs sequentially

```bash
conda activate af3
cd ~/software/alphafold3
export CUDA_VISIBLE_DEVICES=0

for f in ~/software/alphafold3/af_input/json_1/*.json; do
  python run_alphafold.py \
    --json_path="$f" \
    --model_dir=models \
    --db_dir=public_databases \
    --output_dir=af_output
done
```

## 4-GPU parallel

Split the input JSONs into 4 folders (`json_1` ... `json_4`) and run the
following in 4 separate terminals / tmux panes.

```bash
# GPU 0
export CUDA_VISIBLE_DEVICES=0
for f in ~/software/alphafold3/af_input/json_1/*.json; do
  python run_alphafold.py \
    --json_path="$f" --model_dir=models --db_dir=public_databases \
    --output_dir=af_output/pdb_1 &
done

# GPU 1
export CUDA_VISIBLE_DEVICES=1
for f in ~/software/alphafold3/af_input/json_2/*.json; do
  python run_alphafold.py \
    --json_path="$f" --model_dir=models --db_dir=public_databases \
    --output_dir=af_output/pdb_2 &
done

# GPU 2
export CUDA_VISIBLE_DEVICES=2
for f in ~/software/alphafold3/af_input/json_3/*.json; do
  python run_alphafold.py \
    --json_path="$f" --model_dir=models --db_dir=public_databases \
    --output_dir=af_output/pdb_3 &
done

# GPU 3
export CUDA_VISIBLE_DEVICES=3
for f in ~/software/alphafold3/af_input/json_4/*.json; do
  python run_alphafold.py \
    --json_path="$f" --model_dir=models --db_dir=public_databases \
    --output_dir=af_output/pdb_4 &
done

wait
```

## Convert CIF to PDB (optional, for tools that need PDB)

Inside PyMOL:

```
run ~/convert_cif_to_pdb.py
```

Then come back to `02_check_af3_outputs.py` and `03_collect_cifs.py` in
Phase 1 Route A.
