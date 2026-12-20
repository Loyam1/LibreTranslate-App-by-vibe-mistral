# État du projet — modèle direct fr⇄la (à lire par toute nouvelle session)

## Ce qui est déjà fait (sessions précédentes)
- **fr⇄grec** : modèles directs opus-mt-fr-el / el-fr construits, installés, testés OK.
- **fr⇄latin via pivot anglais** : paquets la→en et en→la (préfixe `>>la<<`) installés, testés via API.
- Scripts : `construire_modeles.py`, `patch_argostranslate.py`, `LibreTranslate.pyw`, `README.md` — modifiés, **non commités** (ne pas toucher à LISEZ-MOI.md).
- Patchs argostranslate : DualSentencePieceTokenizer, PrefixSentencePieceTokenizer (lit `target_prefix.txt`), strip `>>xx<<` en sortie.

## Projet en cours : modèle DIRECT fr→la par distillation
Pipeline convenu :
1. **Corpus fr** : ✅ fait — 7 605 phrases dans `corpus/source_fr.txt` (extraites de 4 livres Gutenberg par `corpus/extraire_phrases.py`).
1bis. **Corpus fr bis (registres non littéraires)** : ✅ fait — 6 000 phrases dans `corpus/source_fr_bis.txt` (une/ligne, CRLF, mélangées), à utiliser EN COMPLÉMENT de source_fr.txt pour élargir le vocabulaire. Sources :
   - **Presse** : WMT News Crawl FR 2014 + 2019 (`sources/news_20XX_raw.txt`, flux gzip tronqué en streaming) — ~4 000 phrases retenues.
   - **Wikipédia FR scientifique** : ~1 200 articles de 14 catégories pointues (astrophysique, génétique, neurosciences, climatologie...) via `corpus/recuperer_wikipedia.py` — ~1 700 phrases.
   - **Wikipédia FR général** : articles aléatoires (histoire, géographie, culture...) — ~300 phrases (les intros d'articles aléatoires sont souvent trop courtes ; le réservoir presse/wiki science est largement suffisant).
   - Script de génération : `corpus/extraire_phrases_bis.py` (même découpage/filtres que extraire_phrases.py + filtres anti-titres MAJUSCULES, URLs, artefacts ; mot courant français exigé ; dédup normalisée sans accents contre source_fr.txt — recouvrement vérifié : 0 ; dédup interne : 6 000/6 000 uniques).
   - Reserves disponibles si besoin de regénérer/étendre : `sources/news_2019_raw.txt` (23 359 lignes), `sources/news_2014_raw.txt` (23 633), `sources/wiki_raw.jsonl` (1 386 articles, champ `science` true/false). Après filtrage : 24 336 (presse) + 3 736 (wiki science) + 403 (wiki général) phrases gardées.
1ter. **Corpus source organisé en niveaux** : ✅ fait — `corpus/source/`, 15 000 phrases au total (7 605 littéraires + 7 395 presse/wiki), mélangées puis découpées par `corpus/construire_source_niveaux.py` :
   - `source/lots/lot_01.txt` … `lot_30.txt` : 30 fichiers NON cumulés de 500 phrases chacun.
   - `source/niveaux/niveau_00500.txt` … `niveau_15000.txt` : 30 fichiers CUMULÉS — pour entraîner avec N phrases, prendre `niveau_00N00.txt` (plus de niveaux = plus de phrases = plus de temps d'entraînement).
   - Vérifié : 30×500, 15 000/15 000 uniques, niveaux cumulés cohérents avec les lots.
   - Les candidats non littéraires viennent des `source_fr_bis_01..19.txt` (28 475 phrases filtrées au total ; la génération des paires peut continuer à s'appuyer sur ces fichiers, il reste ~21 000 phrases non utilisées dans les niveaux).
2. **Génération fr→la** : à faire par un modèle IA (distillation : l'IA sert de professeur) sur les niveaux de `corpus/source/` (15 000 phrases au total). La génération locale via Qwen 9B (LM Studio, port 1235) est **abandonnée** (trop lente sur ce PC). Le script `corpus/generer_paires.py` reste consultable comme référence de format : `paires.txt` = lignes `français<TAB>latin`, un lot de 20 phrases numérotées `N. traduction` à parser par regex, filtre `valable()` anti non-latin.
3. **Correction** : relecture des paires générées par un modèle de qualité (2e modèle = correcteur), puis dédup.
4. **Complément paires RÉELLES fr-la** : ✅ fait (21/12) — fusionné dans `corpus/corpus_final.tsv` :
   - **Tatoeba fr-la** (OPUS v2026-07-08) : 4 792 paires humaines → 4 499 après filtres/dédup (`Tatoeba.fr-la.fr/.la`).
   - **Bible Crampon 1923 ↔ Vulgate Clémentine**, alignée verset à verset (`bible_align.py`, sources `FreCrampon.json` + `VulgClementine.json`) : 33 715 paires réelles → 33 404 après dédup (`paires_bible.txt`). Registre biblique (latin vulgate, ecclésiastique) — vraies traductions humaines, mais style différent du latin classique du reste du corpus.
   - **`corpus/corpus_final.tsv`** : 52 900 paires uniques, mélangées (seed 42) = `corpus_final_train.tsv` (51 900) + `corpus_final_dev.tsv` (1 000, jeu de validation jamais vu à l'entraînement). Contrôles : NF!=2 = 0, doublons fr = 0. La dédup a préféré les paires réelles aux paires générées en cas de conflit (3 paires générées écartées).
   - La génération IA reste le fondement du corpus (15 000 paires dans `paires.txt`) ; les paires réelles servent d'ancrage de qualité. Pas besoin de Google Translate ni d'autre MT pour l'instant.
5. **Fine-tuning** sur un serveur 8 Go RAM (CPU, 24/7) : Marian ~75M, base `Helsinki-NLP/opus-mt-fr-es` continuée sur fr→la, transformers CPU, 1-3 jours estimés. Script à écrire.
6. **Conversion CTranslate2 + empaquetage** via `construire_modeles.py` (paire directe fr→la, SANS target_prefix), installation dans `%LOCALAPPDATA%\..\..\.local\share\argos-translate\packages`.

## Contraintes environnement
- Windows, Python via `py -3.12 -X utf8`.
- HF : `HF_HUB_DISABLE_XET=1` (DNS/CDN instables).
- LM Studio (port 1235) sur ce PC : lent, chargement ~15 min, ~1,5 token/s — ne PAS l'utiliser pour générer le corpus.

## Consignes utilisateur
- Français uniquement pour la communication.
- Ne pas modifier LISEZ-MOI.md.
- Commit seulement sur demande explicite.
