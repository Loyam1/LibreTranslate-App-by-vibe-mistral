# -*- coding: utf-8 -*-
"""Génère le corpus fr->latin via l'API LM Studio — version LOT.

Le traitement du prompt étant long, on regroupe N phrases par requête
pour l'amortir. Sortie : paires.txt (fr<TAB>la par ligne), sauvegardé au
fil de l'eau : le script peut être interrompu et relancé sans perte.

Utilisation :
  py -3.12 -X utf8 generer_paires.py [taille_lot] [port]
"""
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

DOSSIER = Path(__file__).parent
SOURCE = DOSSIER / "source_fr.txt"
PAIRES = DOSSIER / "paires.txt"

MODELE = "qwen3.5-9b"
PORTEFAUT_PORT = 1235
PORTEFAUT_LOT = 20
TIMEOUT_S = 3600          # 1 h : chargement modèle + traitement prompt + génération
SYSTEME = ("Tu traduis du français en latin classique. Pour chaque phrase numérotée, "
           "donne SA traduction latine sur une ligne au format exact « N. traduction ». "
           "Rien d'autre : pas de commentaire, pas d'explication, pas d'introduction.")


def appel(messages: list[dict], port: int) -> str:
    corps = json.dumps({
        "model": MODELE,
        "messages": messages,
        "temperature": 0.2,
        "max_tokens": 4000,
        "stream": False,
    }).encode("utf-8")
    req = urllib.request.Request(
        f"http://localhost:{port}/v1/chat/completions",
        data=corps, headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
        contenu = json.loads(r.read().decode("utf-8"))
    message = contenu["choices"][0]["message"]
    return (message.get("content") or message.get("reasoning_content") or "")


def traduire_lot(phrases: list[str], port: int) -> dict[int, str]:
    """Traduit un lot numéroté ; renvoie {numéro: traduction}."""
    numéroté = "\n".join(f"{i+1}. {p}" for i, p in enumerate(phrases))
    messages = [
        {"role": "system", "content": SYSTEME},
        {"role": "user", "content": numéroté},
    ]
    texte = appel(messages, port)
    texte = re.sub(r" softened", "", texte, flags=re.S)  # retire un éventuel bloc de réflexion
    résultats: dict[int, str] = {}
    for ligne in texte.splitlines():
        m = re.match(r"\s*(\d+)[.)]\s*(.+)", ligne.strip())
        if m:
            n = int(m.group(1))
            if 1 <= n <= len(phrases) and n not in résultats:
                résultats[n] = m.group(2).strip().strip('"«» ')
    return résultats


def valable(la: str) -> bool:
    """Rejette les 'traductions' vides ou manifestement non latines."""
    if not (2 <= len(la) <= 400):
        return False
    lettres = sum(c.isalpha() for c in la)
    if lettres < len(la) * 0.6:
        return False
    if re.search(r"[ÀÂÄÉÈÊËÎÏÔÖÙÛÜŸÇàâäéèêëîïôöùûüÿç]", la):
        return False  # le latin n'a pas d'accents français
    if re.search(r"\b(translation|traduction|latin|phrase)\b", la, re.I):
        return False
    return True


def main() -> None:
    taille_lot = int(sys.argv[1]) if len(sys.argv) > 1 else PORTEFAUT_LOT
    port = int(sys.argv[2]) if len(sys.argv) > 2 else PORTEFAUT_PORT

    phrases = [s for s in SOURCE.read_text(encoding="utf-8").splitlines() if s.strip()]

    faites: set[str] = set()
    if PAIRES.exists():
        for ligne in PAIRES.read_text(encoding="utf-8").splitlines():
            if "\t" in ligne:
                faites.add(ligne.split("\t", 1)[0])
    restantes = [p for p in phrases if p not in faites]
    print(f"{len(phrases)} sources, {len(faites)} déjà faites, {len(restantes)} à faire", flush=True)

    lot_num = 0
    with PAIRES.open("a", encoding="utf-8") as sortie:
        for début in range(0, len(restantes), taille_lot):
            lot = restantes[début:début + taille_lot]
            lot_num += 1
            t0 = time.time()
            essai = 0
            résultats: dict[int, str] = {}
            while essai < 3:
                try:
                    résultats = traduire_lot(lot, port)
                    break
                except Exception as e:
                    essai += 1
                    print(f"  lot {lot_num} : échec ({e}), essai {essai}/3", flush=True)
                    time.sleep(10 * essai)
            écrites = 0
            for i, fr in enumerate(lot):
                la = résultats.get(i + 1, "")
                if valable(la):
                    sortie.write(f"{fr}\t{la}\n")
                    écrites += 1
            sortie.flush()
            print(f"lot {lot_num} [{début+1}-{début+len(lot)}/{len(restantes)}] : "
                  f"{écrites}/{len(lot)} paires en {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
