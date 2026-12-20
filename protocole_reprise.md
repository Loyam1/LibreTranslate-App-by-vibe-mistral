# Protocole de reprise — RÉVISION du style (corpus LibreTranslate)

## Objectif
Resserrer le style du latin de corpus/paires.txt vers le latin classique :
- ordre des mots SOV (verbe en fin de clause quand c'est naturel, incises type inquit au milieu, négations en tête, questions avec -ne) ;
- accords corrigés (cas, genre, nombre) ;
- gallicismes remplacés quand une équivalence classique claire existe (on → infinitif personnel/passif, temps → tempus, etc.) ;
- 1re colonne (français) laissée STRICTEMENT inchangée.

## Méthode (par lots de 100, avec reprise)
1. Compteur courant = nb de lignes de corpus/paires_v2.txt (fichier de sortie, démarre vide).
2. read_file corpus/paires.txt offset=<nb> limit=100.
3. Réécrire la 2e colonne en latin classique ; conserver la 1re colonne à l'identique.
4. write_file corpus/_rev.txt.
5. Vérif : wc -l _rev.txt (100) ; awk -F'\t' 'NF!=2' _rev.txt | wc -l (0) ;
   paste -d'|' <(sed -n 'N+1,N+100p' paires.txt | cut -f1 | tr -d '\r' | cut -c1-25) <(cut -f1 _rev.txt | tr -d '\r' | cut -c1-25) > /tmp/cr.txt
   awk -F'|' '$1!=$2{print NR}' /tmp/cr.txt (rien = 1res colonnes identiques).
6. cat _rev.txt >> paires_v2.txt && rm _rev.txt ; wc -l paires_v2.txt.
7. Mise à jour de ce fichier + todo après chaque jalon de 500.

## État — TERMINÉ (18/12)
Révision complète réalisée par 4 sessions parallèles (modèle mistral-5-0-nano) :
- p1 : 1–2000, p2 : 2001–4000, p3 : 4001–6000, p4 : 6001–7605 — toutes validées.
Fusion en corpus/paires_v2.txt, 2 dérives de colonne française corrigées (lignes 4862 et 5643),
fins de ligne normalisées LF, puis paires_v2.txt RENOMMÉ en corpus/paires.txt.
- Ancienne version conservée : corpus/paires_v1_backup.txt (7605 lignes, latin d'origine).
- Fichiers intermédiaires paires_v2_p1..p4 supprimés.
Contrôles finaux sur corpus/paires.txt : 7605 lignes, NF!=2 = 0, colonne latine vide = 0,
doublons fr = 0, colonne française = 0 écart avec l'ancienne version.
Le protocole est clos.

## Rappels
- Réponses en français ; ne rien installer ; ne pas toucher LISEZ-MOI.md.
- Windows / Git Bash : /c/Users/mayol_qo0tzvv/Desktop/LibreTranslate/corpus.
- JAMAIS de heredoc bash : toujours write_file + append.
- À la fin : 7605 lignes, 0 défaut, 1res colonnes identiques à paires.txt, unicité cut -f1 | sort | uniq -d = 0.
