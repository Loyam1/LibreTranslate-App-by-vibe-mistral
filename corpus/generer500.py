#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Génère 500 traductions fr->la avec le checkpoint-3900 pour correction humaine.
Lecture : ~/LibreTranslate/corpus/corpus_final_train.tsv
Écriture : ~/LibreTranslate/echantillon_gen.tsv (fr<TAB>la_généré)
"""
import random
import sys
import torch
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

CORPUS = "/home/mayol/LibreTranslate/corpus/corpus_final_train.tsv"
CHECKPOINT = "/home/mayol/LibreTranslate/sortie_frla/checkpoint-3900"
SORTIE = "/home/mayol/LibreTranslate/echantillon_gen.tsv"
N = 500
SEED = 123

def main():
    print("[1/5] Lecture du corpus...", flush=True)
    with open(CORPUS, "r", encoding="utf-8") as f:
        lignes = [l.rstrip("\n") for l in f if l.strip()]
    paires = []
    for l in lignes:
        parts = l.split("\t")
        if len(parts) >= 2:
            paires.append((parts[0], parts[1]))
    print(f"      {len(paires)} paires lues", flush=True)

    random.seed(SEED)
    indice = random.sample(range(len(paires)), N)
    echantillon = [paires[i] for i in sorted(indice)]
    print(f"[2/5] Échantillon de {N} paires tiré (seed={SEED})", flush=True)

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
