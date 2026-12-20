# -*- coding: utf-8 -*-
"""Extrait les phrases des livres Gutenberg -> source_fr.txt (une phrase/ligne).

- retire l'entête et le pied de page Gutenberg
- découpe en phrases (approximatif mais suffisant)
- filtre : longueur, pas de lignes de dialogue pur, pas de numéros
"""
import re
import unicodedata
from pathlib import Path

DOSSIER = Path(__file__).parent
SORTIE = DOSSIER / "source_fr.txt"

def nettoyer_gutenberg(texte: str) -> str:
    # Enlève tout avant la première ligne "*** START" et après "*** END"
    m = re.search(r"\*\*\* ?START OF (THE|THIS) PROJECT GUTENBERG.*?\*\*\*", texte, re.S)
    if m:
        texte = texte[m.end():]
    m = re.search(r"\*\*\* ?END OF (THE|THIS) PROJECT GUTENBERG", texte)
    if m:
        texte = texte[:m.start()]
    return texte

def decouper_phrases(texte: str) -> list[str]:
    texte = texte.replace("\r\n", "\n").replace("\r", "\n")
    # joint les lignes de paragraphes
    paragraphes = re.split(r"\n\s*\n", texte)
    phrases: list[str] = []
    for p in paragraphes:
        p = " ".join(p.split())
        if not p:
            continue
        # découpe sur . ! ? suivis d'espace + majuscule/« " ' (
        morceaux = re.split(r"(?<=[.!?»])\s+(?=[A-ZÀ-ÖØ-Þ«\"'])", p)
        phrases.extend(morceaux)
    return phrases

def garder(s: str) -> bool:
    if not (30 <= len(s) <= 180):
        return False
    if s.count('"') % 2 or s.count('«') != s.count('»'):
        return False  # dialogue coupé
    lettres = sum(c.isalpha() for c in s)
    if lettres < len(s) * 0.6:
        return False
    if re.search(r"(\d[.]){2,}|^\d+\.|[|_@#<>\[\]{}=+~^]", s):
        return False
    return True

def main() -> None:
    toutes: list[str] = []
    for f in sorted(DOSSIER.glob("livre_*.txt")):
        texte = nettoyer_gutenberg(f.read_text(encoding="utf-8", errors="replace"))
        brutes = decouper_phrases(texte)
        gardées = [s.strip() for s in brutes if garder(s.strip())]
        print(f"{f.name} : {len(brutes)} phrases brutes -> {len(gardées)} gardées")
        toutes.extend(gardées)

    # déduplication insensible à la casse/accents
    vues: set[str] = set()
    uniques: list[str] = []
    for s in toutes:
        clé = "".join(
            c for c in unicodedata.normalize("NFD", s.lower())
            if unicodedata.category(c) != "Mn"
        )
        if clé not in vues:
            vues.add(clé)
            uniques.append(s)

    SORTIE.write_text("\n".join(uniques), encoding="utf-8")
    print(f"total unique : {len(uniques)} phrases -> {SORTIE}")

if __name__ == "__main__":
    main()
