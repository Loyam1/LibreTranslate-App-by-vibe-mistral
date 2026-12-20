# -*- coding: utf-8 -*-
"""Construit corpus/source/ : corpus FR complet à 15 000 phrases, découpé
en niveaux pour adapter le nombre de phrases d'entraînement (et donc le temps
d'entraînement).

Structure créée :
- source/lots/lot_XX.txt      : 30 fichiers NON cumulés de 500 phrases
- source/niveaux/niveau_XXXXX.txt : 30 fichiers CUMULÉS (niveau_00500.txt =
  500 phrases, niveau_01000.txt = 1000 phrases, ... niveau_01500.txt = 15000).
  Pour entraîner avec N phrases, prendre le fichier niveau_00N00.txt.

Composition du bassin (15 000) :
- corpus/source_fr.txt     : 7 605 phrases littéraires (Gutenberg)
- corpus/source_fr_bis.txt : 6 000 phrases presse + Wikipédia (science/général)
- complément presse        : puisé dans les réserves WMT News Crawl
  (sources/news_2014_raw.txt, sources/news_2019_raw.txt) avec les mêmes
  filtres que extraire_phrases_bis.py, dédup contre les deux fichiers ci-dessus.

Les 15 000 phrases sont mélangées (seed fixe) AVANT le découpage, pour que
chaque niveau mélange les registres (littéraire + presse + wiki).
"""
import random
from pathlib import Path

from extraire_phrases_bis import cle_normale, decouper_phrases, garder

DOSSIER = Path(__file__).parent
SOURCES = DOSSIER / "sources"
SORTIE_LOTS = DOSSIER / "source" / "lots"
SORTIE_NIVEAUX = DOSSIER / "source" / "niveaux"

TAILLE_LOT = 500
TOTAL = 15_000


def charger(f: Path) -> list[str]:
    return [l.strip() for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]


def main() -> None:
    random.seed(42)

    # 1) bassin = littéraire (source_fr.txt) + non littéraire (source_fr_bis_XX.txt)
    pool: list[str] = []
    vues: set[str] = set()
    phrases = charger(DOSSIER / "source_fr.txt")
    for s in phrases:
        c = cle_normale(s)
        if c not in vues:
            vues.add(c)
            pool.append(s)
    print(f"source_fr.txt : {len(phrases)} phrases")

    candidats: list[str] = []
    vues_candidats: set[str] = set()
    for f in sorted(DOSSIER.glob("source_fr_bis_*.txt")):
        lot_bis = charger(f)
        for s in lot_bis:
            c = cle_normale(s)
            if c not in vues and c not in vues_candidats:
                vues.add(c)
                vues_candidats.add(c)
                candidats.append(s)
        print(f"{f.name} : {len(lot_bis)} phrases")
    print(f"candidats non littéraires uniques : {len(candidats)}")

    # prélèvement pour atteindre le total voulu
    besoin = TOTAL - len(pool)
    random.shuffle(candidats)
    pool.extend(candidats[:besoin])
    print(f"prélevé des candidats : {min(besoin, len(candidats))} (besoin {besoin})")
    print(f"bassin final : {len(pool)}")

    # 3) mélange puis découpage en lots/niveaux
    random.shuffle(pool)
    SORTIE_LOTS.mkdir(parents=True, exist_ok=True)
    SORTIE_NIVEAUX.mkdir(parents=True, exist_ok=True)

    nb_lots = len(pool) // TAILLE_LOT
    for i in range(nb_lots):
        lot = pool[i * TAILLE_LOT:(i + 1) * TAILLE_LOT]
        (SORTIE_LOTS / f"lot_{i + 1:02d}.txt").write_text("\n".join(lot) + "\n", encoding="utf-8")
        cumul = pool[:(i + 1) * TAILLE_LOT]
        (SORTIE_NIVEAUX / f"niveau_{(i + 1) * TAILLE_LOT:05d}.txt").write_text(
            "\n".join(cumul) + "\n", encoding="utf-8")

    reste = len(pool) % TAILLE_LOT
    if reste:
        print(f"ATTENTION : {reste} phrases non placées (pas un multiple de {TAILLE_LOT})")

    print(f"{nb_lots} lots de {TAILLE_LOT} -> {SORTIE_LOTS}")
    print(f"{nb_lots} niveaux cumulés -> {SORTIE_NIVEAUX}")
    print(f"total : {nb_lots * TAILLE_LOT} phrases")


if __name__ == "__main__":
    main()
