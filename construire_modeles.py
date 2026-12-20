# -*- coding: utf-8 -*-
"""Construit les modèles de traduction DIRECTS espagnol<->français
et français<->grec au format .argosmodel, à partir des modèles
officiels OPUS-MT (Helsinki-NLP).

Étapes par paire de langues :
  1. Conversion en CTranslate2 (quantification int8).
  2. CORRECTIF CRUCIAL : "add_source_eos": true dans model/config.json.
     (OPUS-MT ajoute </s> à la source ; sans ce réglage, la traduction
     produit des répétitions sans fin.)
  3. Copie des tokenizers SentencePiece source.spm / target.spm depuis
     le dépôt Hugging Face.
  4. Copie du dossier stanza (découpage de phrases) depuis un paquet
     officiel X<->en installé.
  5. Empaquetage en .argosmodel et installation.

Durée : ~10-15 min (téléchargements + conversion).
"""
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

from huggingface_hub import hf_hub_download

OUT = Path("modeles")
# Chaque paire : (source, cible, modèle HF, préfixe de langue cible ou None).
# Les modèles multilingues (ex. opus-mt-en-ROMANCE) exigent un préfixe
# ">>code<<" en début de phrase source pour sélectionner la langue cible.
PAIRS = [
    ("es", "fr", "Helsinki-NLP/opus-mt-es-fr", None),
    ("fr", "es", "Helsinki-NLP/opus-mt-fr-es", None),
    ("fr", "el", "Helsinki-NLP/opus-mt-fr-el", None),
    ("el", "fr", "Helsinki-NLP/opus-mt-el-fr", None),
    # Latin : pas de modèle direct fr<->la public ; on passe par l'anglais
    # (le latin fait partie du groupe « ROMANCE » d'OPUS-MT). LibreTranslate
    # pivote ensuite automatiquement fr -> en -> la et la -> en -> fr.
    ("la", "en", "Helsinki-NLP/opus-mt-ROMANCE-en", None),
    ("en", "la", "Helsinki-NLP/opus-mt-en-ROMANCE", ">>la<<"),
]
LANG_NAMES = {
    "es": "Spanish",
    "fr": "French",
    "en": "English",
    "el": "Greek",
    "la": "Latin",
}


def stanza_dir_for(lang: str) -> Path | None:
    """Récupère le dossier stanza d'un paquet officiel lang<->en installé."""
    from argostranslate import package as argos_pkg

    argos_pkg.update_package_index()
    for p in argos_pkg.get_available_packages():
        if {p.from_code, p.to_code} == {lang, "en"}:
            try:
                p.install()
            except Exception:
                pass  # peut-être déjà installé
    for p in argos_pkg.get_installed_packages():
        if {p.from_code, p.to_code} == {lang, "en"}:
            stanza = Path(p.package_path) / "stanza"
            if stanza.exists():
                return stanza
    return None


def build(from_code: str, to_code: str, model_id: str, target_prefix: str | None = None) -> Path:
    name = f"translate-{from_code}_{to_code}"
    pkg_dir = OUT / name
    model_dir = pkg_dir / "model"
    model_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n=== {from_code} -> {to_code} ({model_id}) ===")

    # 1. Conversion CTranslate2 int8
    print("Conversion CTranslate2 (int8)…")
    subprocess.run(
        [sys.executable, "-m", "ctranslate2.converters.transformers",
         "--model", model_id, "--output_dir", str(model_dir),
         "--quantization", "int8", "--force"],
        check=True,
    )

    # 2. add_source_eos : correctif crucial
    cfg_path = model_dir / "config.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    cfg["add_source_eos"] = True
    cfg_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    print("config.json : add_source_eos = true  (correctif anti-répétitions)")

    # 3. SentencePiece source/cible
    for fname in ("source.spm", "target.spm"):
        shutil.copy(hf_hub_download(model_id, fname), pkg_dir / fname)
    print("source.spm + target.spm copiés")

    # 3bis. Préfixe de langue cible pour les modèles multilingues
    if target_prefix:
        (pkg_dir / "target_prefix.txt").write_text(target_prefix, encoding="utf-8")
        print(f"target_prefix.txt = {target_prefix}")

    # 4. stanza (découpage de phrases), depuis un paquet officiel X<->en
    stanza = stanza_dir_for(from_code) or stanza_dir_for(to_code)
    if stanza is not None:
        shutil.copytree(stanza, pkg_dir / "stanza", dirs_exist_ok=True)
        print(f"stanza copié depuis {stanza}")
    else:
        print("AVERTISSEMENT : stanza introuvable, paquet sans découpage de phrases")

    # 5. metadata + empaquetage .argosmodel
    metadata = {
        "package_version": "1.9",
        "argos_version": "1.9.0",
        "from_code": from_code,
        "from_name": LANG_NAMES[from_code],
        "to_code": to_code,
        "to_name": LANG_NAMES[to_code],
    }
    (pkg_dir / "metadata.json").write_text(
        json.dumps(metadata, indent=4), encoding="utf-8"
    )

    model_file = OUT / f"{name}-1_9.argosmodel"
    with zipfile.ZipFile(model_file, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(pkg_dir.rglob("*")):
            if path.is_file():
                # Le dossier racine doit être inclus dans l'archive :
                # install_from_path extrait le zip directement dans le
                # dossier des paquets Argos.
                zf.write(path, f"{name}-1_9/{path.relative_to(pkg_dir).as_posix()}")
    print(f"Paquet créé : {model_file}")
    return model_file


def main() -> None:
    OUT.mkdir(exist_ok=True)
    pairs = PAIRS
    if len(sys.argv) > 1:
        # Construction sélective : python construire_modeles.py la en
        wanted = set(sys.argv[1:])
        pairs = [p for p in PAIRS if p[0] in wanted or p[1] in wanted]
    files = [build(*pair) for pair in pairs]

    print("\nInstallation des paquets…")
    from argostranslate import package as argos_pkg

    for f in files:
        argos_pkg.install_from_path(f)
    for p in argos_pkg.get_installed_packages():
        print(f"  installé : {p}")


if __name__ == "__main__":
    main()
