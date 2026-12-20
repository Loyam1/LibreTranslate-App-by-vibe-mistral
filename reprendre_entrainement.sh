#!/usr/bin/env bash
# Reprend l'entraînement fr->la après un redémarrage du serveur (crontab @reboot).
cd /home/mayol/LibreTranslate || exit 1

# Déjà en cours ?
if pgrep -f entrainer_modeles.py >/dev/null 2>&1; then
    exit 0
fi

# Déjà terminé (la phrase de fin n'apparaît que quand l'entraînement s'achève) ?
if grep -q "Meilleur modèle sauvegardé" entrainement.log 2>/dev/null; then
    exit 0
fi

export MODELE_BASE=/home/mayol/LibreTranslate/modele_base
REP=""
ls -d sortie_frla/checkpoint-* >/dev/null 2>&1 && REP="--reprendre"

nohup python3 entrainer_modeles.py \
    --train corpus/corpus_final_train.tsv \
    --dev corpus/corpus_final_dev.tsv \
    --sortie /home/mayol/LibreTranslate/sortie_frla \
    --epoques 12 --batch 8 --accumulation 4 --lr 2e-4 --patience 3 $REP \
    >> /home/mayol/LibreTranslate/entrainement.log 2>&1 &
