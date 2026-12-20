# -*- coding: utf-8 -*-
"""
Convertit le checkpoint fr->la local en paquet Argos .argosmodel
(adaptation de construire_modeles.py pour un modèle local, paire fr->la).

Usage : py -3.12 -X utf8 convertir_frla_local.py
Entrée : export_modele/checkpoint-3900 (model.safetensors + tokenizers)
Sortie : modeles/translate-fr_la-1_9.argosmodel (NON installé)
Test   : traduit 3 phrases avec ctranslate2 + SentencePiece.
"""
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

SRC = Path("export_modele/checkpoint-3900")
OUT = Path("modeles")
NAME = "translate-fr_la"
PKG_DIR = OUT / NAME
MODEL_DIR = PKG_DIR / "model"


def main():
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Conversion CTranslate2 int8 depuis le checkpoint local
    print("Conversion CTranslate2 (int8)…")
    subprocess.run(
        [sys.executable, "-m", "ctranslate2.converters.transformers",
         "--model", str(SRC), "--output_dir", str(MODEL_DIR),
         "--quantization", "int8", "--force"],
        check=True,
    )

    # 2. Correctif anti-répétitions
    cfg_path = MODEL_DIR / "config.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    cfg["add_source_eos"] = True
    cfg_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    print("config.json : add_source_eos = true")

    # 3. Tokenizers SentencePiece depuis le checkpoint
    for fname in ("source.spm", "target.spm"):
        shutil.copy(SRC / fname, PKG_DIR / fname)
    print("source.spm + target.spm copiés")

    # 4. stanza depuis un paquet officiel installé (fr ou la)
    from argostranslate import package as argos_pkg
    stanza = None
    for p in argos_pkg.get_installed_packages():
        if {p.from_code, p.to_code} in ({"fr", "en"}, {"la", "en"}):
            candidate = Path(p.package_path) / "stanza"
            if candidate.exists():
                stanza = candidate
                break
    if stanza is not None:
        shutil.copytree(stanza, PKG_DIR / "stanza", dirs_exist_ok=True)
        print(f"stanza copié depuis {stanza}")
    else:
        print("AVERTISSEMENT : stanza introuvable")

    # 5. Metadata + empaquetage (sans installation)
    metadata = {
        "package_version": "1.9",
        "argos_version": "1.9.0",
        "from_code": "fr",
        "from_name": "French",
        "to_code": "la",
        "to_name": "Latin",
    }
    (PKG_DIR / "metadata.json").write_text(
        json.dumps(metadata, indent=4), encoding="utf-8")
    model_file = OUT / f"{NAME}-1_9.argosmodel"
    with zipfile.ZipFile(model_file, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(PKG_DIR.rglob("*")):
            if path.is_file():
                zf.write(path, f"{NAME}-1_9/{path.relative_to(PKG_DIR).as_posix()}")
    print(f"Paquet créé (non installé) : {model_file}")

    # 6. Test de génération local (ctranslate2 + SentencePiece)
    print("\n=== Test de génération ===")
    import ctranslate2
    import sentencepiece as spm
    sp_src = spm.SentencePieceProcessor(model_file=str(PKG_DIR / "source.spm"))
    sp_tgt = spm.SentencePieceProcessor(model_file=str(PKG_DIR / "target.spm"))
    translator = ctranslate2.Translator(str(MODEL_DIR), device="cpu")
    tests = [
        "Je ne sais pas.",
        "L'Iran a déclaré la guerre aux États-Unis.",
        "Bonjour, comment allez-vous ?",
    ]
    for fr in tests:
        tokens = sp_src.encode(fr, out_type=str) + ["</s>"]
        results = translator.translate_batch([tokens], max_decoding_length=128)
        la = sp_tgt.decode(results[0].hypotheses[0])
        print(f"FR : {fr}\nLA : {la}\n")


if __name__ == "__main__":
    main()
