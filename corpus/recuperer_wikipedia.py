# -*- coding: utf-8 -*-
"""Récupère des articles Wikipédia FR via l'API MediaWiki -> wiki_raw.jsonl

Deux sources de titres :
- articles ALÉATOIRES (generator=random) : registre encyclopédique général
  (histoire, géographie, sport, culture, personnes, lieux...)
- articles de CATÉGORIES SCIENTIFIQUES pointues : registre scientifique

Pour chaque article on prend l'extrait en clair (intro, explaintext+exintro,
batch de 20 titres par requête). Sortie : wiki_raw.jsonl, 1 objet JSON/ligne
{"titre": ..., "texte": ...}
"""
import json
import random
import time
import urllib.parse
import urllib.request
from pathlib import Path

DOSSIER = Path(__file__).parent
SORTIE = DOSSIER / "sources" / "wiki_raw.jsonl"

API = "https://fr.wikipedia.org/w/api.php"
HEADERS = {"User-Agent": "corpus-fr-distillation/1.0 (usage: extraction de phrases pour MT local)"}

# Catégories scientifiques (contiennent majoritairement des pages d'articles)
CATEGORIES_SCIENCE = [
    "Catégorie:Astrophysique",
    "Catégorie:Génétique",
    "Catégorie:Neurosciences",
    "Catégorie:Chimie organique",
    "Catégorie:Mécanique quantique",
    "Catégorie:Évolutionnisme",
    "Catégorie:Immunologie",
    "Catégorie:Climatologie",
    "Catégorie:Minéralogie",
    "Catégorie:Biologie cellulaire",
    "Catégorie:Aéronautique",
    "Catégorie:Informatique théorique",
    "Catégorie:Écologie",
    "Catégorie:Pharmacologie",
    "Catégorie:Vulcanologie",
]

NB_TITRES_ALEATOIRES = 1400   # via generator=random (70 requêtes de 20)
NB_TITRES_PAR_CATEGORIE = 400  # échantillon par catégorie


def api(params: dict) -> dict:
    params = dict(params, format="json")
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=HEADERS)
    for essai in range(5):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            attente = 10 * (essai + 1) if "429" in str(e) else 2 * (essai + 1)
            print(f"  ! erreur ({e}), nouvelle tentative dans {attente}s")
            time.sleep(attente)
    return {}


def titres_aleatoires(n: int) -> list[str]:
    titres: list[str] = []
    while len(titres) < n:
        data = api({
            "action": "query",
            "generator": "random",
            "grnnamespace": 0,
            "grnlimit": 20,
            "prop": "title",
        })
        pages = (data.get("query") or {}).get("pages") or {}
        nouveaux = [p["title"] for p in pages.values() if "title" in p]
        if not nouveaux:
            break
        titres.extend(nouveaux)
        time.sleep(0.6)
    return titres[:n]


def titres_categorie(cat: str, n: int) -> list[str]:
    titres: list[str] = []
    offset = ""
    while len(titres) < n:
        params = {
            "action": "query",
            "list": "categorymembers",
            "cmtitle": cat,
            "cmtype": "page",
            "cmlimit": 500,
        }
        if offset:
            params["cmcontinue"] = offset
        data = api(params)
        membres = ((data.get("query") or {}).get("categorymembers")) or []
        if not membres:
            break
        titres.extend(m["title"] for m in membres if m.get("ns") == 0)
        cont = data.get("continue") or {}
        offset = cont.get("cmcontinue", "")
        if not offset:
            break
        time.sleep(0.6)
    return titres[:n]


def extraits(titres: list[str]) -> list[dict]:
    """Extrait (intro, texte clair) par lots de 20 titres."""
    resultat: list[dict] = []
    for i in range(0, len(titres), 20):
        lot = titres[i:i + 20]
        data = api({
            "action": "query",
            "prop": "extracts",
            "explaintext": 1,
            "exintro": 1,
            "exlimit": "max",
            "redirects": 1,
            "titles": "|".join(lot),
        })
        pages = (data.get("query") or {}).get("pages") or {}
        for p in pages.values():
            texte = (p.get("extract") or "").strip()
            if p.get("title") and len(texte) > 80:
                resultat.append({"titre": p["title"], "texte": texte})
        if i % 200 == 0:
            print(f"  extraits : {len(resultat)} articles...")
        time.sleep(0.5)
    return resultat


def main() -> None:
    random.seed(42)

    print("1/4 titres aléatoires...")
    alea = titres_aleatoires(NB_TITRES_ALEATOIRES)
    print(f"  {len(alea)} titres aléatoires")

    print("2/4 titres des catégories scientifiques...")
    titres_science: list[str] = []
    for cat in CATEGORIES_SCIENCE:
        t = titres_categorie(cat, NB_TITRES_PAR_CATEGORIE)
        print(f"  {cat} : {len(t)} titres")
        titres_science.extend(t)
    # dédup en conservant l'ordre, échantillonnage pour l'équilibre
    vus: set[str] = set()
    titres_science = [t for t in titres_science if not (t in vus or vus.add(t))]
    random.shuffle(titres_science)
    titres_science = titres_science[:1200]
    print(f"  {len(titres_science)} titres scientifiques retenus")

    # articles aléatoires : retirer ceux déjà dans science
    sci = set(titres_science)
    alea = [t for t in alea if t not in sci]
    random.shuffle(alea)
    alea = alea[:1200]

    print("3/4 extraits des articles scientifiques...")
    articles_science = extraits(titres_science)
    for a in articles_science:
        a["science"] = True
    print("4/4 extraits des articles aléatoires...")
    articles_alea = extraits(alea)
    for a in articles_alea:
        a["science"] = False

    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    with SORTIE.open("w", encoding="utf-8") as f:
        for a in articles_science + articles_alea:
            f.write(json.dumps(a, ensure_ascii=False) + "\n")
    print(f"total : {len(articles_science) + len(articles_alea)} articles -> {SORTIE}")


if __name__ == "__main__":
    main()
