# Aligne FreCrampon (fr) et VulgClementine (la) verset à verset -> paires_bible.txt
import json, re, unicodedata

def norm(s):
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", s.lower())

def charger(f):
    d = json.load(open(f, encoding="utf-8"))["books"]
    return {norm(b["name"]): b for b in d}

fr = charger("FreCrampon.json")
la = charger("VulgClementine.json")
communs = [k for k in fr if k in la]
print(f"livres communs: {len(communs)}/{len(fr)}")
manquants = [k for k in fr if k not in la]
if manquants:
    print("sans correspondance:", manquants)

paires = []
for k in communs:
    ch_fr, ch_la = fr[k]["chapters"], la[k]["chapters"]
    nch = min(len(ch_fr), len(ch_la))
    for ci in range(nch):
        def versets(ch):
            if isinstance(ch, dict) and "verses" in ch:
                return {v["verse"]: v["text"] for v in ch["verses"]}
            if isinstance(ch, list):
                return {i + 1: t for i, t in enumerate(ch)}
            return {int(k): t for k, t in ch.items() if k != "chapter"}
        v_fr, v_la = versets(ch_fr[ci]), versets(ch_la[ci])
        for vi in sorted(set(v_fr) & set(v_la)):
            f = re.sub(r"\s+", " ", str(v_fr[vi])).strip()
            l = re.sub(r"\s+", " ", str(v_la[vi])).strip()
            if not f or not l:
                continue
            # filtres de qualité
            if len(f) < 15 or len(l) < 12:          # trop court
                continue
            r = len(l) / len(f)
            if r < 0.5 or r > 3.5:                   # ratio suspect
                continue
            if f == l:
                continue
            paires.append((f, l))

print(f"paires alignées et filtrées: {len(paires)}")
with open("paires_bible.txt", "w", encoding="utf-8", newline="\n") as out:
    for f, l in paires:
        out.write(f + "\t" + l + "\n")
print("paires_bible.txt écrit.")
