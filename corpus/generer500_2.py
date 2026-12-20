#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Génère 500 traductions fr->la (lot 2) avec checkpoint-3900.
Exclut les 500 paires déjà tirées avec seed=123 (pilote).
Lecture : ~/LibreTranslate/corpus/corpus_final_train.tsv
Écriture : ~/LibreTranslate/echantillon_gen2.tsv (fr<TAB>la_généré)
"""
import random
import torch
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

CORPUS = "/home/mayol/LibreTranslate/corpus/corpus_final_train.tsv"
CHECKPOINT = "/home/mayol/LibreTranslate/sortie_frla/checkpoint-3900"
SORTIE = "/home/mayol/LibreTranslate/echantillon_gen2.tsv"
N = 500
SEED_PILOTE = 123
SEED_LOT2 = 456

def main():
    print("[1/5] Lecture du corpus...", flush=True)
    with open(CORPUS, "r", encoding="utf-8") as f:
        lignes = [l.rstrip("\n") for l in f if l.strip()]
    paires = []
    for l in lignes:
        parts = l.split("\t")
        if len(parts) >= 2:
            paires.append((parts[0], parts[1]))
    total = len(paires)
    print(f"      {total} paires lues", flush=True)

    # Reproduire l'échantillon du pilote (seed 123) pour l'exclure
    random.seed(SEED_PILOTE)
    indices_pilote = set(random.sample(range(total), N))
    print(f"      {len(indices_pilote)} paires du pilote exclues", flush=True)

    # Index restants
    indices_restants = [i for i in range(total) if i not in indices_pilote]
    print(f"      {len(indices_restants)} paires disponibles pour le lot 2", flush=True)

    # Tirer le nouvel échantillon (seed 456)
    random.seed(SEED_LOT2)
    nouveau = random.sample(indices_restants, N)
    echantillon = [paires[i] for i in sorted(nouveau)]
    print(f"[2/5] Échantillon lot 2 de {N} paires tiré (seed={SEED_LOT2})", flush=True)

    print("[3/5] Chargement du tokenizer et du modèle...", flush=True)
    tokenizer = AutoTokenizer.from_pretrained(CHECKPOINT)
    modele = AutoModelForSeq2SeqLM.from_pretrained(CHECKPOINT)
    modele.eval()
    print("      Modèle chargé.", flush=True)

    print("[4/5] Génération des traductions (décodage glouton)...", flush=True)
    resultats = []
    with torch.no_grad():
        for i, (fr, _la_ref) in enumerate(echantillon):
            inputs = tokenizer(fr, return_tensors="pt", truncation=True, max_length=128)
            outputs = modele.generate(
                **inputs,
                num_beams=1,
                max_length=128,
                do_sample=False,
            )
            la = tokenizer.decode(outputs[0], skip_special_tokens=True)
            resultats.append((fr, la))
            if (i + 1) % 50 == 0:
                print(f"      {i+1}/{N} générées...", flush=True)

    print("[5/5] Écriture de la sortie...", flush=True)
    with open(SORTIE, "w", encoding="utf-8") as f:
        for fr, la in resultats:
            f.write(f"{fr}\t{la}\n")
    print(f"TERMINE : {len(resultats)} lignes écrites dans {SORTIE}", flush=True)

if __name__ == "__main__":
    main()
