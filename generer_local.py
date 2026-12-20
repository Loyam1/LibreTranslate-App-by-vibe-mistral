# -*- coding: utf-8 -*-
"""Génère des paires fr->la en LOCAL avec le modèle exporté (CTranslate2).
Source des phrases françaises : corpus/source_fr_bis_01.txt (registre non littéraire).
Sortie : corpus/paires_locales_test.tsv (fr<TAB>la).
Usage : py -3.12 -X utf8 generer_local.py [nb_phrases]
"""
import sys
from pathlib import Path

import ctranslate2
import sentencepiece as spm

NB = int(sys.argv[1]) if len(sys.argv) > 1 else 100
OFFSET = int(sys.argv[2]) if len(sys.argv) > 2 else 0
SORTIE = sys.argv[3] if len(sys.argv) > 3 else "corpus/paires_locales_test.tsv"

sp_src = spm.SentencePieceProcessor(model_file="modeles/translate-fr_la/source.spm")
sp_tgt = spm.SentencePieceProcessor(model_file="modeles/translate-fr_la/target.spm")
translator = ctranslate2.Translator("modeles/translate-fr_la/model", device="cpu")

fichiers = sorted(Path("corpus").glob("source_fr_bis_*.txt"))
lignes = []
for f in fichiers:
    lignes.extend(l.strip() for l in f.read_text(encoding="utf-8").splitlines() if l.strip())
phrases = lignes[OFFSET:OFFSET + NB]

resultats = []
for i, fr in enumerate(phrases, 1):
    tokens = sp_src.encode(fr, out_type=str) + ["</s>"]
    res = translator.translate_batch([tokens], max_decoding_length=128, beam_size=2)
    la = sp_tgt.decode(res[0].hypotheses[0])
    resultats.append((fr, la))
    if i % 20 == 0:
        print(f"{i}/{len(phrases)} générées…")

sortie = Path(SORTIE)
sortie.write_text(
    "".join(f"{fr}\t{la}\n" for fr, la in resultats), encoding="utf-8")
print(f"Terminé : {len(resultats)} paires écrites dans {sortie}")
for fr, la in resultats[:5]:
    print(f"FR : {fr}\nLA : {la}\n")
