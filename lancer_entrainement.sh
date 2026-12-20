#!/usr/bin/env bash
# Lanceur du fine-tuning fr->la sur serveur Linux (CPU, 8 Go RAM).
# Usage : bash lancer_entrainement.sh
set -euo pipefail

# Dépendances (si absentes) :
#   pip install torch transformers sentencepiece sacrebleu

# Évite les téléchargements XET (plus robuste si DNS instable) :
export HF_HUB_DISABLE_XET=1
export TOKENIZERS_PARALLELISM=false

# Monte le dossier du projet si le script est lancé depuis ailleurs :
cd "$(dirname "$0")"

python3 entrainer_modeles.py \
    --train corpus/corpus_final_train.tsv \
    --dev corpus/corpus_final_dev.tsv \
    --sortie sortie_frla \
    --epoques 12 \
    --batch 8 \
    --accumulation 4 \
    --lr 2e-4 \
    --patience 3 \
    "$@"
