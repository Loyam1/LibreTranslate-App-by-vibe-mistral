#!/usr/bin/env bash
# Installation des dépendances ML sur le serveur (mode utilisateur).
set -x
python3 -m pip install --user --break-system-packages --timeout 60 --retries 3 \
    torch --index-url https://download.pytorch.org/whl/cpu
python3 -m pip install --user --break-system-packages --timeout 60 \
    transformers sentencepiece sacrebleu
echo "INSTALL_TERMINEE"
python3 -c "import torch, transformers; print('torch', torch.__version__, '| transformers', transformers.__version__)"
