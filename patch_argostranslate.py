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

PREFIX_CLASS = '''

class PrefixSentencePieceTokenizer(DualSentencePieceTokenizer):
    """Dual tokenizer that prepends a target-language token to the input.

    Needed for multilingual OPUS-MT models (e.g. opus-mt-en-ROMANCE) which
    require a source prefix like ">>la<<" to select the target language.
    The prefix is read from the package's target_prefix.txt file.
    """

    def __init__(self, source_model_file: Path, target_model_file: Path, prefix: str):
        super().__init__(source_model_file, target_model_file)
        self.prefix = prefix

    def encode(self, sentence: str) -> List[str]:
        # Le jeton de langue doit être passé ENTIER : le modèle SentencePiece
        # ne le connaît pas, mais il figure dans le vocabulaire du modèle
        # CTranslate2 converti.
        return [self.prefix] + self.lazy_source().encode(sentence, out_type=str)

    def decode(self, tokens: List[str]) -> str:
        # Retire le jeton de langue que le modèle recopie en début de sortie.
        while tokens and tokens[0].startswith(">>") and tokens[0].endswith("<<"):
            tokens = tokens[1:]
        return super().decode(tokens)
'''

# --- 1. tokenizer.py : ajouter la classe DualSentencePieceTokenizer ---------
tok = TOK.read_text(encoding="utf-8")
if "class DualSentencePieceTokenizer" in tok:
    print("tokenizer.py : déjà patché, rien à faire")
else:
    TOK.write_text(tok + DUAL_CLASS + PREFIX_CLASS, encoding="utf-8")
    print("tokenizer.py : classes DualSentencePieceTokenizer et PrefixSentencePieceTokenizer ajoutées")

if "class PrefixSentencePieceTokenizer" not in tok:
    # tokenizer déjà patché pour le dual mais pas pour le préfixe
    TOK.write_text(tok + PREFIX_CLASS, encoding="utf-8")
    print("tokenizer.py : classe PrefixSentencePieceTokenizer ajoutée")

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

# --- 3. package.py : préfixe de langue cible (modèles multilingues) ----------
pkg = PKG.read_text(encoding="utf-8")
if "PrefixSentencePieceTokenizer" in pkg:
    print("package.py : préfixe déjà patché, rien à faire")
else:
    old_dual = '''        if src_spm_path.exists() and trg_spm_path.exists():
            from argostranslate.tokenizer import DualSentencePieceTokenizer

            self.tokenizer = DualSentencePieceTokenizer(src_spm_path, trg_spm_path)'''
    new_dual = '''        if src_spm_path.exists() and trg_spm_path.exists():
            from argostranslate.tokenizer import (
                DualSentencePieceTokenizer,
                PrefixSentencePieceTokenizer,
            )

            prefix_path = package_path / "target_prefix.txt"
            if prefix_path.exists():
                self.tokenizer = PrefixSentencePieceTokenizer(
                    src_spm_path,
                    trg_spm_path,
                    prefix_path.read_text(encoding="utf-8").strip(),
                )
            else:
                self.tokenizer = DualSentencePieceTokenizer(src_spm_path, trg_spm_path)'''
    if old_dual not in pkg:
        raise SystemExit(
            "package.py : motif du tokeniseur dual introuvable — "
            "relancez ce script depuis une installation fraîche."
        )
    pkg = pkg.replace(old_dual, new_dual)
    PKG.write_text(pkg, encoding="utf-8")
    print("package.py : chargement du préfixe de langue cible ajouté")

print("Patchs appliqués. Relancez LibreTranslate.pyw.")
