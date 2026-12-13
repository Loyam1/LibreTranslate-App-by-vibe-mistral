# LibreTranslate ES-FR App

Traducteur **100 % local** (aucune connexion Internet requise pour traduire)
**espagnol ↔ français** pour Windows, dans une vraie fenêtre d'application
(sans barre d'URL), avec **traduction directe sans passer par l'anglais**.

> 🤖 **Ce projet a été conçu, débogué et construit de A à Z par Mistral Vibe**,
> l'agent IA de Mistral AI, à la demande de son utilisateur.

## Fonctionnalités

- Fenêtre d'application native (moteur WebView2 intégré à Windows) : pas de
  barre d'URL, comme une vraie app
- Écran de chargement pendant le démarrage du serveur (~15-20 s)
- **Fermer la fenêtre (croix) éteint automatiquement le serveur**
- Traduction directe es↔fr : les modèles officiels Argos/LibreTranslate ne
  fournissent que des paires X↔en ; ici les deux modèles directs ont été
  fabriqués à partir des modèles OPUS-MT de l'université d'Helsinki
  ([Helsinki-NLP/opus-mt-es-fr](https://huggingface.co/Helsinki-NLP/opus-mt-es-fr)
  et [opus-mt-fr-es](https://huggingface.co/Helsinki-NLP/opus-mt-fr-es)),
  convertis en CTranslate2 puis empaquetés au format `.argosmodel`
- L'anglais (en) reste disponible en plus (modèles officiels)

## Installation

Prérequis : [Python 3.10+](https://www.python.org/downloads/) coché
« Add Python to PATH » à l'installation.

Double-cliquez sur **`install.bat`**. Il :

1. installe les dépendances (`libretranslate`, `pywebview`, `ctranslate2`…) ;
2. applique automatiquement les correctifs à `argostranslate` (voir plus bas) ;
3. télécharge et construit les deux modèles directs es↔fr (~10-15 min) ;
4. crée un raccourci **LibreTranslate ES-FR** sur le Bureau.

Ensuite : double-cliquez sur le raccourci (ou sur `LibreTranslate.pyw`),
choisissez espagnol → français ou français → espagnol, et traduisez hors ligne.

## Le bug des répétitions et son correctif (important)

Les modèles OPUS-MT convertis en CTranslate2 produisent des **répétitions sans
fin** avec Argos Translate, pour deux raisons — les deux sont corrigées ici :

1. **EOS source manquant** : OPUS-MT ajoute `</s>` à la fin de la phrase
   source. Le convertisseur CTranslate2 ne le fait pas par défaut. Correctif :
   `"add_source_eos": true` dans `model/config.json` du paquet (fait
   automatiquement par `construire_modeles.py`).
2. **Tokenizers source/cible séparés** : ces modèles ont un modèle SentencePiece
   différent pour la source (`source.spm`) et la cible (`target.spm`), ce que
   `argostranslate` ne gérait pas. Correctif : `patch_argostranslate.py` ajoute
   une classe `DualSentencePieceTokenizer` (encode avec `source.spm`, décode
   avec `target.spm`) et modifie `package.py` pour la charger quand un paquet
   contient `source.spm` + `target.spm`.

⚠️ Une mise à jour de `libretranslate` (`pip install --upgrade libretranslate`)
écrase le patch : relancez simplement `python patch_argostranslate.py`
(idempotent).

## Fichiers

| Fichier | Rôle |
|---|---|
| `LibreTranslate.pyw` | Lanceur : fenêtre d'app + serveur, tout s'arrête à la fermeture |
| `install.bat` | Installation complète en un double-clic |
| `patch_argostranslate.py` | Applique les correctifs (idempotent) |
| `construire_modeles.py` | Construit et installe les modèles directs es↔fr |
| `cree_raccourci.py` | Crée le raccourci sur le Bureau |

## Crédits et licences

- Conception, développement, débogage : **Mistral Vibe** (Mistral AI)
- [LibreTranslate](https://github.com/LibreTranslate/LibreTranslate) /
  [Argos Translate](https://github.com/argosopentech/Argos-Translate) (AGPL) —
  moteur de traduction local
- Modèles : [OPUS-MT](https://github.com/Helsinki-NLP/OPUS-MT) /
  Helsinki-NLP (licence CC-BY / Apache selon les dépôts HF), convertis en
  [CTranslate2](https://github.com/OpenNMT/CTranslate2)
- [pywebview](https://github.com/r0x0r/pywebview) pour la fenêtre native

## Licence

MIT — voir [LICENSE](LICENSE).
