# -*- coding: utf-8 -*-
"""Construit source_fr_bis_NN.txt : des NIVEAUX de 1 500 phrases chacun
à partir de sources NON littéraires (toutes les réserves de sources/ sont utilisées).

Sources (dossier sources/) :
- news_2019_raw.txt / news_2014_raw.txt : WMT News Crawl FR (presse)
- wiki_raw.jsonl : articles Wikipédia FR (intro, texte clair)
  - science (catégories scientifiques) et général (articles aléatoires)

Traitement :
- découpage en phrases (comme extraire_phrases.py)
- filtres : longueur, équilibre des guillemets, ratio de lettres, pas
  d'artefacts (URLs, balises, titres en MAJUSCULES, listes...), français
  vraisemblable (au moins un mot courant)
- déduplication (normalisée sans accents/casse) contre source_fr.txt et en interne
- 1 500 phrases par fichier : chaque niveau contient un mélange homogène des
  registres (~85 % presse, ~13 % wiki science, ~1,5 % wiki général)
- entraînement : utiliser les niveaux 1..k (cumul 1 500 × k phrases) pour
  adapter la taille du corpus au temps d'entraînement disponible
"""
import json
import random
import re
import unicodedata
from pathlib import Path

DOSSIER = Path(__file__).parent
SOURCES = DOSSIER / "sources"
EXISTANT = DOSSIER / "source_fr.txt"

OBJECTIF = 1500  # phrases par fichier (niveau)

MOTS_COURANTS = {
    "le", "la", "les", "de", "des", "du", "un", "une", "et", "est", "dans",
    "pour", "avec", "qui", "que", "sur", "par", "plus", "sont", "au", "aux",
    "ce", "cette", "ces", "il", "elle", "on", "nous", "vous", "ils", "elles",
    "son", "sa", "ses", "leur", "leurs", "mais", "ou", "donc", "or", "ni",
    "car", "ne", "pas", "entre", "après", "avant", "depuis", "ainsi", "alors",
    "aussi", "très", "comme", "dont", "être", "avoir", "fait", "été", "peut",
    "être", "tout", "tous", "autre", "aussi", "moins", "selon", "lors",
    "pendant", "depuis", "contre", "sans", "sous", "chez", "encore", "déjà",
}


def decouper_phrases(texte: str) -> list[str]:
    texte = texte.replace("\r\n", "\n").replace("\r", "\n")
    phrases: list[str] = []
    for p in re.split(r"\n\s*\n|\n(?====)", texte):
        p = " ".join(p.split())
        if not p:
            continue
        morceaux = re.split(r"(?<=[.!?»])\s+(?=[A-ZÀ-ÖØ-Þ«\"'])", p)
        phrases.extend(morceaux)
    return phrases


def est_francais(s: str) -> bool:
    mots = re.findall(r"[a-zà-öø-ÿ]+", s.lower())
    return any(m in MOTS_COURANTS for m in mots)


def garder(s: str) -> bool:
    if not (30 <= len(s) <= 180):
        return False
    if s.count('"') % 2 or s.count('«') != s.count('»'):
        return False
    lettres = sum(c.isalpha() for c in s)
    if lettres < len(s) * 0.6:
        return False
    if re.search(r"(\d[.]){2,}|^\d+\.|[|_@#<>{}\[\]=+~^]", s):
        return False
    # artefacts des sources non littéraires
    if re.search(r"http|www\.|\.jpg|\.png|\.(com|fr|org|net)\b|px\|", s, re.I):
        return False
    if s.count('(') != s.count(')'):
        return False
    maj = sum(1 for c in s if c.isupper())
    if lettres and maj / lettres > 0.4:
        return False  # titres en MAJUSCULES
    if re.search(r"^\W+", s.strip("«» \"'")) is None and s.strip("«» \"'")[:1].isdigit():
        return False
    if re.search(r"\.\.\.|…", s):
        return False
    if not est_francais(s):
        return False
    return True


def cle_normale(s: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", s.lower())
        if unicodedata.category(c) != "Mn"
    )


def extraire_lots() -> dict[str, list[str]]:
    lots: dict[str, list[str]] = {"news": [], "wiki_science": [], "wiki_general": []}

    for annee in ("2019", "2014"):
        f = SOURCES / f"news_{annee}_raw.txt"
        if f.exists():
            lots["news"].extend(decouper_phrases(f.read_text(encoding="utf-8", errors="replace")))

    fwiki = SOURCES / "wiki_raw.jsonl"
    if fwiki.exists():
        for ligne in fwiki.read_text(encoding="utf-8").splitlines():
            if not ligne.strip():
                continue
            art = json.loads(ligne)
            est_science = art.get("science", False)
            cle = "wiki_science" if est_science else "wiki_general"
            lots[cle].extend(decouper_phrases(art.get("texte", "")))
    return lots


def filtrer_dedup(brutes: list[str], vues: set[str]) -> list[str]:
    gardées: list[str] = []
    for s in brutes:
        s = s.strip()
        if garder(s):
            c = cle_normale(s)
            if c not in vues:
                vues.add(c)
                gardées.append(s)
    return gardées


def main() -> None:
    random.seed(42)

    # clés du corpus littéraire existant (à ne pas recopier)
    vues: set[str] = set()
    if EXISTANT.exists():
        for ligne in EXISTANT.read_text(encoding="utf-8").splitlines():
            if ligne.strip():
                vues.add(cle_normale(ligne.strip()))
    print(f"dédup : {len(vues)} phrases existantes chargées")

    lots_bruts = extraire_lots()
    lots: dict[str, list[str]] = {}
    for cle, brutes in lots_bruts.items():
        lots[cle] = filtrer_dedup(brutes, vues)
        print(f"{cle} : {len(brutes)} phrases brutes -> {len(lots[cle])} gardées")

    total = sum(len(v) for v in lots.values())
    n_niveaux = -(-total // OBJECTIF)
    print(f"total : {total} phrases -> {n_niveaux} niveaux de {OBJECTIF}")

    # chaque niveau reçoit une part homogène de chaque registre
    ordre = ["news", "wiki_science", "wiki_general"]
    quotas = {cle: len(lots[cle]) / n_niveaux for cle in ordre}
    curseurs = {cle: 0 for cle in ordre}
    for niveau in range(1, n_niveaux + 1):
        niveau_phrases: list[str] = []
        reste = OBJECTIF if niveau < n_niveaux else total - (n_niveaux - 1) * OBJECTIF
        for cle in ordre:
            debut = round(quotas[cle] * (niveau - 1))
            fin = min(len(lots[cle]), round(quotas[cle] * niveau))
            pris = min(fin - debut, reste)
            niveau_phrases.extend(lots[cle][debut:debut + pris])
            reste -= pris
        # combler si une source est épuisée, en alternant les autres
        i = 0
        while reste > 0 and any(curseurs[cle] < len(lots[cle]) for cle in ordre):
            cle = ordre[i % len(ordre)]
            if curseurs[cle] < len(lots[cle]):
                niveau_phrases.append(lots[cle][curseurs[cle]])
                curseurs[cle] += 1
                reste -= 1
            i += 1
        random.shuffle(niveau_phrases)
        sortie = DOSSIER / f"source_fr_bis_{niveau:02d}.txt"
        sortie.write_text("\n".join(niveau_phrases) + "\n", encoding="utf-8")
        print(f"niveau {niveau:02d} : {len(niveau_phrases)} phrases -> {sortie.name}")


if __name__ == "__main__":
    main()
