# -*- coding: utf-8 -*-
"""Applique les correctifs nécessaires aux modèles directs es<->fr.

Sans ces deux patchs, les modèles OPUS-MT convertis en CTranslate2
produisent des répétitions sans fin avec argostranslate :
  1. le tokeniseur d'argostranslate ne gère pas les paquets ayant un
     modèle SentencePiece distinct pour la source et la cible ;
  2. il faut charger ce tokeniseur quand un paquet contient
     source.spm + target.spm.

Le script est idempotent : le relancer ne fait rien de nouveau.
"""
from pathlib import Path

import argostranslate

SITE = Path(argostranslate.__file__).parent
TOK = SITE / "tokenizer.py"
PKG = SITE / "package.py"

DUAL_CLASS = '''

class DualSentencePieceTokenizer(Tokenizer):
    """Tokenizer with separate SentencePiece models for source and target.

    Needed for OPUS-MT style packages where source.spm != target.spm:
    encodes input with the source model, decodes output with the target model.
    """

    def __init__(self, source_model_file: Path, target_model_file: Path):
        self.source_model_file = source_model_file
        self.target_model_file = target_model_file
        self.source_processor = None
        self.target_processor = None

    def lazy_source(self) -> spm.SentencePieceProcessor:
        if self.source_processor is None:
            self.source_processor = spm.SentencePieceProcessor(
                model_file=str(self.source_model_file)
            )
        return self.source_processor

    def lazy_target(self) -> spm.SentencePieceProcessor:
        if self.target_processor is None:
            self.target_processor = spm.SentencePieceProcessor(
                model_file=str(self.target_model_file)
            )
        return self.target_processor

    def encode(self, sentence: str) -> List[str]:
        return self.lazy_source().encode(sentence, out_type=str)

    def decode(self, tokens: List[str]) -> str:
        return (
            self.lazy_target()
            .decode_pieces(tokens)
            .replace("\\u2581", " ")
            .replace("_", " ")
        )
'''

# --- 1. tokenizer.py : ajouter la classe DualSentencePieceTokenizer ---------
tok = TOK.read_text(encoding="utf-8")
if "class DualSentencePieceTokenizer" in tok:
    print("tokenizer.py : déjà patché, rien à faire")
else:
    TOK.write_text(tok + DUAL_CLASS, encoding="utf-8")
    print("tokenizer.py : classe DualSentencePieceTokenizer ajoutée")

# --- 2. package.py : charger cette classe pour les paquets source/target spm
pkg = PKG.read_text(encoding="utf-8")
if "DualSentencePieceTokenizer" in pkg:
    print("package.py : déjà patché, rien à faire")
else:
    old_paths = '''        sp_model_path = package_path / "sentencepiece.model"
        bpe_model_path = package_path / "bpe.model"'''
    new_paths = '''        sp_model_path = package_path / "sentencepiece.model"
        bpe_model_path = package_path / "bpe.model"
        src_spm_path = package_path / "source.spm"
        trg_spm_path = package_path / "target.spm"'''
    old_chain = '''        if sp_model_path.exists():
            self.tokenizer = SentencePieceTokenizer(sp_model_path)'''
    new_chain = '''        if src_spm_path.exists() and trg_spm_path.exists():
            from argostranslate.tokenizer import DualSentencePieceTokenizer

            self.tokenizer = DualSentencePieceTokenizer(src_spm_path, trg_spm_path)
        elif sp_model_path.exists():
            self.tokenizer = SentencePieceTokenizer(sp_model_path)'''
    if old_paths not in pkg or old_chain not in pkg:
        raise SystemExit(
            "package.py : motif introuvable — version d'argostranslate non supportée."
        )
    pkg = pkg.replace(old_paths, new_paths).replace(old_chain, new_chain)
    PKG.write_text(pkg, encoding="utf-8")
    print("package.py : chargement du tokeniseur source/cible ajouté")

print("Patchs appliqués. Relancez LibreTranslate.pyw.")
