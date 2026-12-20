#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fine-tuning fr->la : Marian (Helsinki-NLP/opus-mt-fr-es continué), CPU, 8 Go RAM.
Corpus : corpus/corpus_final_train.tsv (train) + corpus/corpus_final_dev.tsv (validation).

Utilisation (sur le serveur Linux) :
    python3 entrainer_modeles.py \
        --sortie sortie_frla \
        --epoques 12 --batch 8 --accumulation 4 --lr 2e-4

Reprise après interruption : relancer avec --reprendre (repart du dernier checkpoint).
"""
import argparse
import os

# Les checkpoints Marian d'Helsinki-NLP sont au format legacy :
# autoriser leur chargement (source officielle de confiance).
os.environ.setdefault("TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD", "1")

import torch
from torch.utils.data import Dataset
from transformers import (
    AutoModelForSeq2SeqLM,
    AutoTokenizer,
    DataCollatorForSeq2Seq,
    EarlyStoppingCallback,
    Trainer,
    TrainingArguments,
    set_seed,
)

BASE = os.environ.get("MODELE_BASE", "Helsinki-NLP/opus-mt-fr-es")
LONGUEUR_MAX = 128


def lire_tsv(chemin):
    src, tgt = [], []
    with open(chemin, encoding="utf-8") as f:
        for ligne in f:
            parts = ligne.rstrip("\n").split("\t")
            if len(parts) != 2:
                continue
            fr, la = parts
            if fr and la:
                src.append(fr)
                tgt.append(la)
    return src, tgt


class PairesDataset(Dataset):
    def __init__(self, tokenizer, src, tgt):
        enc = tokenizer(
            src,
            text_target=tgt,
            max_length=LONGUEUR_MAX,
            truncation=True,
        )
        self.input_ids = enc["input_ids"]
        self.attention_mask = enc["attention_mask"]
        self.labels = [
            [(l if l != tokenizer.pad_token_id else -100) for l in seq]
            for seq in enc["labels"]
        ]

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, i):
        return {
            "input_ids": self.input_ids[i],
            "attention_mask": self.attention_mask[i],
            "labels": self.labels[i],
        }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", default="corpus/corpus_final_train.tsv")
    ap.add_argument("--dev", default="corpus/corpus_final_dev.tsv")
    ap.add_argument("--sortie", default="sortie_frla")
    ap.add_argument("--epoques", type=int, default=12)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--accumulation", type=int, default=4)  # lot effectif 32
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--patience", type=int, default=3)      # arrêt anticipé
    ap.add_argument("--reprendre", action="store_true")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    set_seed(args.seed)
    torch.set_num_threads(os.cpu_count() or 4)

    tokenizer = AutoTokenizer.from_pretrained(BASE)
    model = AutoModelForSeq2SeqLM.from_pretrained(BASE)
    model.config.use_cache = False  # incompatible avec gradient checkpointing

    print(f"Chargement des données : {args.train}")
    src, tgt = lire_tsv(args.train)
    print(f"  {len(src)} paires d'entraînement")
    train_ds = PairesDataset(tokenizer, src, tgt)
    src_d, tgt_d = lire_tsv(args.dev)
    print(f"  {len(src_d)} paires de validation")
    dev_ds = PairesDataset(tokenizer, src_d, tgt_d)

    collator = DataCollatorForSeq2Seq(tokenizer, model=model, label_pad_token_id=-100)

    targs = TrainingArguments(
        output_dir=args.sortie,
        num_train_epochs=args.epoques,
        per_device_train_batch_size=args.batch,
        per_device_eval_batch_size=args.batch,
        gradient_accumulation_steps=args.accumulation,
        learning_rate=args.lr,
        warmup_steps=500,
        lr_scheduler_type="linear",
        weight_decay=0.01,
        eval_strategy="epoch",
        save_strategy="epoch",
        save_total_limit=2,
        load_best_model_at_end=True,
        metric_for_best_model="eval_loss",
        greater_is_better=False,
        logging_steps=100,
        seed=args.seed,
        use_cpu=True,               # serveur CPU
        dataloader_num_workers=2,
        report_to=[],
    )

    trainer = Trainer(
        model=model,
        args=targs,
        train_dataset=train_ds,
        eval_dataset=dev_ds,
        data_collator=collator,
        callbacks=[EarlyStoppingCallback(early_stopping_patience=args.patience)],
    )

    ckpt = None
    if args.reprendre:
        # reprendre depuis le checkpoint le plus récent
        cands = sorted(
            (d for d in os.listdir(args.sortie) if d.startswith("checkpoint-")),
            key=lambda d: int(d.split("-")[-1]),
        ) if os.path.isdir(args.sortie) else []
        if cands:
            ckpt = os.path.join(args.sortie, cands[-1])
            print(f"Reprise depuis {ckpt}")

    trainer.train(resume_from_checkpoint=ckpt)

    # sauvegarde du meilleur modèle (chargé automatiquement grâce à
    # load_best_model_at_end)
    final = os.path.join(args.sortie, "meilleur_modele")
    trainer.save_model(final)
    tokenizer.save_pretrained(final)
    print(f"Meilleur modèle sauvegardé dans {final}")
    print("Étape suivante : python3 evaluer_modeles.py --modele", final)


if __name__ == "__main__":
    main()
