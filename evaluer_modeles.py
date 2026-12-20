#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Évalue un modèle fr->la sur le jeu de validation : BLEU, chrF et exemples.

Utilisation :
    python3 evaluer_modeles.py --modele sortie_frla/meilleur_modele --n 300
"""
import argparse

from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

try:
    import sacrebleu
except ImportError:
    sacrebleu = None


def lire_tsv(chemin, n=None):
    paires = []
    with open(chemin, encoding="utf-8") as f:
        for ligne in f:
            parts = ligne.rstrip("\n").split("\t")
            if len(parts) == 2 and parts[0] and parts[1]:
                paires.append((parts[0], parts[1]))
            if n and len(paires) >= n:
                break
    return paires


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modele", default="sortie_frla/meilleur_modele")
    ap.add_argument("--dev", default="corpus/corpus_final_dev.tsv")
    ap.add_argument("--n", type=int, default=300, help="nb de phrases à évaluer")
    ap.add_argument("--beam", type=int, default=4)
    args = ap.parse_args()

    tokenizer = AutoTokenizer.from_pretrained(args.modele)
    model = AutoModelForSeq2SeqLM.from_pretrained(args.modele)
    model.eval()

    paires = lire_tsv(args.dev, args.n)
    sources = [p[0] for p in paires]
    references = [[p[1] for p in paires]]

    print(f"Génération de {len(paires)} traductions (beam={args.beam})...")
    entrees = tokenizer(sources, return_tensors="pt", padding=True,
                        truncation=True, max_length=128)
    with __import__("torch").no_grad():
        sorties = model.generate(
            **entrees,
            max_length=128,
            num_beams=args.beam,
            early_stopping=True,
        )
    hypotheses = tokenizer.batch_decode(sorties, skip_special_tokens=True)

    if sacrebleu is not None:
        bleu = sacrebleu.corpus_bleu(hypotheses, references)
        chrf = sacrebleu.corpus_chrf(hypotheses, references)
        print(f"BLEU : {bleu.score:.2f}")
        print(f"chrF : {chrf.score:.2f}")
    else:
        print("sacrebleu non installé : pip install sacrebleu")

    print("\n--- Exemples (source | référence | modèle) ---")
    for i in range(0, min(10, len(paires))):
        print(f"FR : {paires[i][0]}")
        print(f"RÉF: {paires[i][1]}")
        print(f"MOD: {hypotheses[i]}")
        print()


if __name__ == "__main__":
    main()
