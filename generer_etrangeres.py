# -*- coding: utf-8 -*-
"""Génère 10 000 paires fr->la avec termes non latins préservés (ADN, OTAN, anglicismes...).
Méthode : masquage des termes étrangers par des placeholder avant génération,
restauration exacte afterwards ; les paires où un placeholder est perdu sont écartées.
Sortie : corpus/paires_etrangeres.tsv (fr<TAB>la).
Usage : py -3.12 -X utf8 generer_etrangeres.py [nb]
"""
import random
import re
import sys
from pathlib import Path

import ctranslate2
import sentencepiece as spm

NB = int(sys.argv[1]) if len(sys.argv) > 1 else 10000
OFFSET_CAND = int(sys.argv[2]) if len(sys.argv) > 2 else 0
SORTIE = sys.argv[3] if len(sys.argv) > 3 else "corpus/paires_etrangeres.tsv"
random.seed(789)

ACRONYME = re.compile(r"\b[A-Z]{2,}\b")
ETRANGERS = re.compile(
    r"\b(internet|software|email|e-mail|website|web|DNA|RNA|GPS|USB|HTTP|URL|"
    r"WhatsApp|Google|Facebook|Twitter|Instagram|YouTube|Skype|Zoom|COVID|"
    r"start-up|fair-play|booking|marketing|management|online|offline|download|"
    r"upload|streaming|podcast|blog| chatbot)\b", re.IGNORECASE)

# Corpus de phrases candidates : sources filtrées + presse brute + littéraire
lignes = []
for f in sorted(Path("corpus").glob("source_fr_bis_*.txt")):
    lignes.extend(l.strip() for l in f.read_text(encoding="utf-8").splitlines() if l.strip())
for f in ["corpus/sources/news_2014_raw.txt", "corpus/sources/news_2019_raw.txt"]:
    lignes.extend(
        l.strip()
        for l in Path(f).read_text(encoding="utf-8", errors="ignore").splitlines()
        if l.strip() and "http" not in l and len(l) < 400)
lignes.extend(
    l.strip()
    for l in Path("corpus/source_fr.txt").read_text(encoding="utf-8").splitlines()
    if l.strip() and "\t" not in l)
lignes = list(dict.fromkeys(lignes))  # dédup
avec_termes = [l for l in lignes if ACRONYME.search(l) or ETRANGERS.search(l)]
restek = [l for l in lignes if l not in set(avec_termes)]
random.shuffle(avec_termes)
random.shuffle(restek)
candidates = (avec_termes + restek)[OFFSET_CAND:OFFSET_CAND + NB]
print(f"total uniques : {len(lignes)} | avec termes étrangers : {len(avec_termes)} | generation : {len(candidates)}")

sp_src = spm.SentencePieceProcessor(model_file="modeles/translate-fr_la/source.spm")
sp_tgt = spm.SentencePieceProcessor(model_file="modeles/translate-fr_la/target.spm")
translator = ctranslate2.Translator("modeles/translate-fr_la/model", device="cpu")

resultats = []
skip = 0
sortie = Path(SORTIE)
fout = sortie.open("w", encoding="utf-8", newline="\n")
for fr in candidates:
    if len(resultats) >= NB:
        break
    termes = ACRONYME.findall(fr) + ETRANGERS.findall(fr)
    # Masquage avec placeholders uniques (si termes étrangers présents)
    masque = fr
    placeholders = []
    for i, t in enumerate(termes):
        ph = f"ZXQ{i}ZXQ"
        placeholders.append((ph, t))
        masque = masque.replace(t, ph, 1)
    tokens = sp_src.encode(masque, out_type=str) + ["</s>"]
    res = translator.translate_batch([tokens], max_decoding_length=128, beam_size=1)
    la = sp_tgt.decode(res[0].hypotheses[0])
    # Restauration : si un placeholder a été perdu, on écarte la paire
    ok = True
    for ph, t in placeholders:
        if ph not in la:
            ok = False
            break
        la = la.replace(ph, t)
    if not ok or "ZXQ" in la:
        skip += 1
        continue
    resultats.append((fr, la))
    fout.write(f"{fr}\t{la}\n")
    fout.flush()
    if len(resultats) % 500 == 0:
        print(f"{len(resultats)} paires valides ({skip} écartées)…")

fout.close()
print(f"Terminé : {len(resultats)} paires écrites dans {sortie} ({skip} écartées)")
for fr, la in resultats[:5]:
    print(f"FR : {fr}\nLA : {la}\n")
