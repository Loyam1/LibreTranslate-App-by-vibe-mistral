#!/usr/bin/env python3
# Convertit le checkpoint Marian legacy en safetensors local (contournement
# du poids weights_only=True imposé par transformers v5 / torch >= 2.6).
import os

import torch
from huggingface_hub import hf_hub_download
from transformers import AutoConfig, AutoModelForSeq2SeqLM, AutoTokenizer

BASE = "Helsinki-NLP/opus-mt-fr-es"
OUT = os.path.expanduser("~/LibreTranslate/modele_base")

config = AutoConfig.from_pretrained(BASE)
model = AutoModelForSeq2SeqLM.from_config(config)

p = hf_hub_download(BASE, "pytorch_model.bin")
print("Chargement des poids :", p)
sd = torch.load(p, map_location="cpu", weights_only=False)
res = model.load_state_dict(sd, strict=False)
print("clés manquantes :", res.missing_keys[:5])
print("clés inattendues :", res.unexpected_keys[:5])

model.save_pretrained(OUT, safe_serialization=True)
tok = AutoTokenizer.from_pretrained(BASE)
tok.save_pretrained(OUT)
print("CONVERTI :", OUT)
