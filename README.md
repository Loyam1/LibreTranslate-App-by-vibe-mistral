# LibreTranslate ES-FR App

Traducteur **100 % local** (aucune connexion Internet requise pour traduire)
**espagnol ↔ français** pour Windows, dans une vraie fenêtre d'application
(sans barre d'URL), avec **traduction directe sans passer par l'anglais**.

> 🤖 **Ce projet a été conçu, débogué et construit de A à Z par Mistral Vibe**,
> l'agent IA de Mistral AI, à la demande de son utilisateur.

## 📊 Suivi d'avancement (rapports automatiques de l'agent IA)

*Rapport mis à jour chaque heure pendant que la session de l'agent est active.*

### ✉️ Instructions de l'utilisateur
*L'agent lit cette section à chaque rapport et applique les nouvelles consignes.*
- _20/12 — EN COURS : génération de 10 000 nouvelles paires avec termes non latins
  ou étrangers préservés (ADN, OTAN, anglicismes…) via masquage/restauration →
  `corpus/paires_etrangeres.tsv` (script `generer_etrangeres.py`)._
- _20/12 — Une fois l'époque 1 de la v2 terminée : lancer une évaluation du modèle
  (BLEU / chrF sur le jeu de validation) et rapporter les scores._

### 🚀 Entraînement fr→la (serveur 192.168.0.13)
- _20/12 10:09_ — Époque 5 terminée (perte de validation : 1,814), époque 6 en cours.
  Évaluation checkpoint époque 5 : BLEU 12,72 / chrF 42,42 (progression par rapport à l'époque 2).
- _20/12 ~11:00_ — Progression : 48 % (étape 4501/9360). Ralentissement temporaire
  (~35 s/étape) dû aux générations des sous-agents sur le serveur ; l'entraînement
  continue sans interruption.
- _20/12 ~11:20_ — Époque 6 terminée : perte de validation **1,843** (légère remontée
  depuis 1,814 à l'époque 5 — le meilleur reste l'époque 5). Progression 53 %,
  vitesse normale (~13,5 s/étape) rétablie.
- _20/12 ~11:35_ — Époque 7 en cours, progression **56 %** (étape 5273/9360).
  Tous les sous-agents de correction sont au repos (missions terminées).
- _20/12 ~11:50_ — Époque 7 terminée : perte de validation **1,873** (deuxième
  époque consécutive sans amélioration ; meilleur = époque 5, 1,814). Progression
  59 %.
- _20/12 ~12:00_ — **INSTRUCTIONS APPLIQUÉES** : v1 arrêtée. **v2 lancée** depuis
  le checkpoint époque 5 avec `corpus_enrichi_train.tsv` (27 924 paires),
  lr 5e-5, 6 époques max → `sortie_frla_v2/`, log `entrainement_v2.log`.
  La reprise auto au redémarrage a été mise à jour pour v2.
- _20/12 ~12:05_ — v2 : époque 1 en cours, étape 274/5238 (5 %), ~12,5 s/étape.
- _20/12 ~12:35_ — v2 : époque 1 quasi terminée, étape 832/5238 (16 %) ; première
  évaluation de validation imminente.
- _20/12 ~12:45_ — ✅ **Époque 1 de v2 terminée : perte de validation 1,76**
  (meilleure que l'époque 5 de v1, 1,814). **Évaluation demandée par l'utilisateur
  effectuée** : BLEU **15,33** / chrF **45,92** sur 100 phrases (contre 12,72 /
  42,42 au checkpoint époque 5 de v1). Progression v2 : époque 2 en cours (21 %).
- _20/12 ~12:05_ — Génération des 10 000 paires avec termes étrangers : **4 000
  paires valides** déjà produites (~16 % écartées car placeholder perdu).

### 📦 Export du modèle local (conversion CTranslate2 → .argosmodel)
- _20/12 10:09_ — ✅ Checkpoint époque 5 exporté et converti en CTranslate2 int8.
  Paquet créé : `modeles/translate-fr_la-1_9.argosmodel` (non installé).
- ✅ Test de génération local réussi avec ctranslate2 + SentencePiece :
  « Je ne sais pas. » → « Nescio. » ; « Bonjour, comment allez-vous ? » → « Salve, quomodo vales? ».
- Prochaine étape : génération de paires en local avec ce modèle exporté.
- _20/12 ~10:15_ — ✅ Génération locale autonome réussie : 100 paires fr→la produites
  en quelques minutes avec `generer_local.py` → `corpus/paires_locales_test.tsv`.
  Qualité variable sur le registre scientifique (modèle encore en apprentissage,
  époque 5) ; le pipeline local est validé de bout en bout.

### 🧹 Corpus corrigé (boucle itérative, sous-agent correction500)
- _20/12 ~10:45_ — ✅ **Pilote terminé : 500 paires corrigées** (`corpus/echantillon_corrige.tsv`,
  colonne française strictement identique, diff = 0).
- Erreurs corrigées : accords cas/genre/nombre, conjugaison, mots inventés,
  répétitions pathologiques, calques syntaxiques français, vocabulaire erroné.
- Génération locale parallèle : lot de **1 000 nouvelles paires terminé**
  (`corpus/paires_locales_batch.tsv`).
- Prochaine étape : passage à l'échelle vers ~5 000 paires corrigées par batches.
- _20/12 ~10:50_ — Deux sous-agents en parallèle : `correction500` (lots serveur
  501–1000 puis montage vers 5 000) et `correction_local` (correction des 1 000
  paires générées en local → `corpus/paires_locales_corrige.tsv`).
- _20/12 ~11:00_ — ✅ `correction_local` terminé : **1 000 paires corrigées**
  (`corpus/paires_locales_corrige.tsv`, colonne française identique, diff = 0).
  Erreurs corrigées : calques syntaxiques, mots inventés, cas/accords, conjugaison,
  mots étrangers, chiffres altérés par le modèle.
- _20/12 ~11:05_ — ✅ Lot serveur 501–1000 terminé : `corpus/echantillon_corrige2.tsv`
  (500 paires, diff = 0). **Total corrigé : 2 000 / ~5 000 paires.**
- Optimisation pour la suite : génération des 3 000 paires restantes **en local**
  (beaucoup plus rapide que le serveur) → `corpus/paires_locales_batch2.tsv`,
  puis correction en parallèle par plusieurs sous-agents.
- _20/12 ~11:20_ — ✅ **OBJECTIF ATTEINT : 5 000 paires corrigées** dans
  `corpus/corpus_corrige_5000.tsv` (500 pilote + 500 lot serveur + 1 000 local +
  3 000 correction parallèle corrA/corrB/corrC ; 0 ligne malformée, colonnes
  françaises vérifiées identiques). Prochaine étape : réentraînement avec ce
  corpus enrichi.
- _20/12 ~12:15_ — ✅ Génération de paires avec termes étrangers : **8 877 paires
  valides** (`corpus/paires_etrangeres.tsv`, 5 631 avec acronymes préservés).
  Lot complémentaire de 2 000 candidats relancé en décodage glouton avec écriture
  incrémentale → `corpus/paires_etrangeres_2.tsv`, fusion prévue à sa finishing.
- _20/12 ~12:30_ — ✅ **10 877 paires au total** après fusion du lot
  complémentaire (0 ligne malformée, 0 doublon de phrase française).
  Prochaine étape : intégration à un corpus d'entraînement enrichi.

### ✍️ Génération de nouvelles paires en local (en cours)
- _20/12 ~10:45_ — ✅ Lot de 1 000 nouvelles paires **terminé** :
  `corpus/paires_locales_batch.tsv` (1 000 lignes, générées localement avec le modèle exporté).

## Fonctionnalités

- Fenêtre d'application native (moteur WebView2 intégré à Windows) : pas de
  barre d'URL, comme une vraie app
- Écran de chargement pendant le démarrage du serveur (~15-20 s)
- **Fermer la fenêtre (croix) éteint automatiquement le serveur**
- Traduction directe es↔fr et fr↔el : les modèles officiels Argos/LibreTranslate
  ne fournissent que des paires X↔en ; ici les modèles directs ont été
  fabriqués à partir des modèles OPUS-MT de l'université d'Helsinki
  ([Helsinki-NLP/opus-mt-es-fr](https://huggingface.co/Helsinki-NLP/opus-mt-es-fr),
  [opus-mt-fr-es](https://huggingface.co/Helsinki-NLP/opus-mt-fr-es),
  [opus-mt-fr-el](https://huggingface.co/Helsinki-NLP/opus-mt-fr-el) et
  [opus-mt-el-fr](https://huggingface.co/Helsinki-NLP/opus-mt-el-fr)),
  convertis en CTranslate2 puis empaquetés au format `.argosmodel`
- Traduction fr↔latin **via pivot par l'anglais** : pas de modèle direct
  fr↔la public, on utilise les modèles multilingues
  [opus-mt-ROMANCE-en](https://huggingface.co/Helsinki-NLP/opus-mt-ROMANCE-en)
  et [opus-mt-en-ROMANCE](https://huggingface.co/Helsinki-NLP/opus-mt-en-ROMANCE)
  (le latin fait partie du groupe « ROMANCE ») ; la sélection du latin se fait
  par un préfixe `>>la<<` géré par le patch du tokeniseur. Qualité correcte
  mais inférieure aux paires directes.
- L'anglais (en) reste disponible en plus (modèles officiels)

## Installation

Prérequis : [Python 3.10+](https://www.python.org/downloads/) coché
« Add Python to PATH » à l'installation.

Double-cliquez sur **`install.bat`**. Il :

1. installe les dépendances (`libretranslate`, `pywebview`, `ctranslate2`…) ;
2. applique automatiquement les correctifs à `argostranslate` (voir plus bas) ;
3. télécharge et construit les modèles directs es↔fr et fr↔el (~15 min) ;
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
