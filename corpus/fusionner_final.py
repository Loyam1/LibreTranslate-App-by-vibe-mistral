# Fusionne paires.txt (15 000) + paires_bible.txt + Tatoeba -> corpus_final.tsv (+ train/dev)
import random, re

def charger(f):
    out = []
    for ligne in open(f, encoding="utf-8"):
        l = ligne.rstrip("\r\n")
        if not l:
            continue
        parts = l.split("\t")
        if len(parts) != 2:
            continue
        fr, la = parts
        fr = re.sub(r"\s+", " ", fr).strip()
        la = re.sub(r"\s+", " ", la).strip()
        if not fr or not la or fr == la:
            continue
        if len(fr) < 8 or len(la) < 8:
            continue
        r = len(la) / len(fr)
        if r < 0.4 or r > 4.0:
            continue
        out.append((fr, la))
    return out

# 1. paires réelles d'abord (priorité en cas de doublon de phrase française)
toutes = []
tato = list(zip(open("Tatoeba.fr-la.fr", encoding="utf-8").read().splitlines(),
                open("Tatoeba.fr-la.la", encoding="utf-8").read().splitlines()))
with open("_tatoeba_raw.txt", "w", encoding="utf-8", newline="\n") as f:
    for fr, la in tato:
        f.write(fr + "\t" + la + "\n")
tata = charger("_tatoeba_raw.txt")
bible = charger("paires_bible.txt")
gen = charger("paires.txt")
print(f"Tatoeba valides: {len(tata)} | Bible: {len(bible)} | générées: {len(gen)}")

vues = set()
# Réduction de la part biblique : échantillon de 6 500 paires (~25 % du corpus final)
import random as _r
_r.seed(42)
if len(bible) > 6500:
    bible = _r.sample(bible, 6500)
    print(f"bible réduite à: {len(bible)}")
for source, nom in ((tata, "tatoeba"), (bible, "bible"), (gen, "gen")):
    ajoutees = 0
    for fr, la in source:
        cle = fr.casefold()
        if cle in vues:
            continue
        vues.add(cle)
        toutes.append((fr, la))
        ajoutees += 1
    print(f"  {nom}: {ajoutees} ajoutées (dédup cumulée: {len(vues)})")

random.seed(42)
random.shuffle(toutes)
n_dev = 1000
dev, train = toutes[:n_dev], toutes[n_dev:]
with open("corpus_final_dev.tsv", "w", encoding="utf-8", newline="\n") as f:
    for fr, la in dev:
        f.write(fr + "\t" + la + "\n")
with open("corpus_final_train.tsv", "w", encoding="utf-8", newline="\n") as f:
    for fr, la in train:
        f.write(fr + "\t" + la + "\n")
with open("corpus_final.tsv", "w", encoding="utf-8", newline="\n") as f:
    for fr, la in toutes:
        f.write(fr + "\t" + la + "\n")
print(f"corpus_final.tsv: {len(toutes)} paires (train {len(train)} + dev {n_dev})")
