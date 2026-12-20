#!/usr/bin/env bash
# Reprend l'entraînement fr->la v2 (depuis époque 5 + corpus enrichi) après redémarrage.
cd /home/mayol/LibreTranslate || exit 1

if pgrep -f entrainer_modeles.py >/dev/null 2>&1; then
    exit 0
fi

if grep -q "Meilleur modèle sauvegardé" entrainement_v2.log 2>/dev/null; then
    exit 0
fi

export MODELE_BASE=/home/mayol/LibreTranslate/sortie_frla/checkpoint-3900
REP=""
ls -d sortie_frla_v2/checkpoint-* >/dev/null 2>&1 && REP="--reprendre"

nohup python3 entrainer_modeles.py \
    --train corpus/corpus_enrichi_train.tsv \
    --dev corpus/corpus_final_dev.tsv \
    --sortie /home/mayol/LibreTranslate/sortie_frla_v2 \
    --epoques 6 --batch 8 --accumulation 4 --lr 5e-5 --patience 3 $REP \
    >> /home/mayol/LibreTranslate/entrainement_v2.log 2>&1 &
