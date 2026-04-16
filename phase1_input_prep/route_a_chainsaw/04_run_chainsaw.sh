#!/usr/bin/env bash
# -----------------------------------------------------------------------
# Run Chainsaw domain prediction on a directory of PDB/CIF files,
# distributing work across all available GPUs.
#
# Usage:
#   ./04_run_chainsaw.sh <input_dir> <output_dir> <chainsaw_dir>
#
# Example:
#   ./04_run_chainsaw.sh ./prechainsaw ./chainsawed ~/software/chainsaw-main
#
# Output: one `{basename}_domains.json` per input file, placed in output_dir.
# -----------------------------------------------------------------------

set -euo pipefail

INPUT_DIR="${1:-./prechainsaw}"
OUTPUT_DIR="${2:-./chainsawed}"
CHAINSAW_DIR="${3:-$HOME/software/chainsaw-main}"

if [[ ! -d "$CHAINSAW_DIR" ]]; then
    echo "Error: Chainsaw install '$CHAINSAW_DIR' not found." >&2
    exit 1
fi
if [[ ! -d "$INPUT_DIR" ]]; then
    echo "Error: input dir '$INPUT_DIR' not found." >&2
    exit 1
fi
mkdir -p "$OUTPUT_DIR"

# Detect GPUs (fall back to 1 CPU-only job if nvidia-smi is unavailable)
if command -v nvidia-smi >/dev/null 2>&1; then
    NGPU=$(nvidia-smi -L | wc -l)
else
    NGPU=1
fi
echo "Detected $NGPU GPU(s)"

shopt -s nullglob
FILES=("$INPUT_DIR"/*.pdb "$INPUT_DIR"/*.cif)
N=${#FILES[@]}
if (( N == 0 )); then
    echo "No PDB/CIF files found in $INPUT_DIR"
    exit 0
fi
echo "Found $N file(s) to process"

cd "$CHAINSAW_DIR"

# Round-robin across GPUs, waiting each batch of NGPU to finish
for ((i = 0; i < N; i++)); do
    GPU_ID=$((i % NGPU))
    INPUT_FILE="${FILES[$i]}"
    BASENAME=$(basename "$INPUT_FILE")
    BASENAME="${BASENAME%.*}"
    OUTPUT_FILE="$OUTPUT_DIR/${BASENAME}_domains.json"

    echo "Processing $BASENAME on GPU $GPU_ID"
    CUDA_VISIBLE_DEVICES="$GPU_ID" python predict.py \
        --input "$INPUT_FILE" \
        --output "$OUTPUT_FILE" \
        --device cuda &

    if (( (i + 1) % NGPU == 0 )); then
        wait
    fi
done

wait
echo "All files processed. Results in $OUTPUT_DIR"
