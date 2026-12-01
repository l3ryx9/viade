#!/usr/bin/env python3
"""Remappe les IDs de ressources dans tout le smali apres recompilation.

Le dex injecte contient les IDs en dur (const v0, 0x7f090005, tableaux
R$styleable, couleurs inlignees...). apktool peut reattribuer les IDs a la
recompilation : on recalcule ancien -> nouveau depuis deux dumps aapt2 et on
.reecrit toutes les constantes correspondantes.

Usage : sync_r_ids.py <ancien apk> <nouveau apk> <racine smali>
"""
import pathlib
import re
import subprocess
import sys

if len(sys.argv) < 4:
    raise SystemExit("usage: sync_r_ids.py <ancien.apk> <nouveau.apk> <racine smali>")

OLD_APK, NEW_APK, SMALI = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])

# Couleurs dont on a change la valeur dans res/values/colors.xml.
# (le rose ViaProtect est aussi ecrit en dur dans le smali)
COLOR_MAP = {
    0xFFE91E63: 0xFF1E88E5,   # colorPrimary / accent rose -> bleu
}


def dump(apk):
    out = subprocess.run(["aapt2", "dump", "resources", apk],
                         capture_output=True, text=True, check=True).stdout
    ids = {}
    for m in re.finditer(r"^\s*resource (0x[0-9a-f]+) (\w+)/(\S+)", out, re.M):
        ids[m.group(2) + "/" + m.group(3)] = int(m.group(1), 16)
    return ids


old = dump(OLD_APK)
new = dump(NEW_APK)

remap = {}
renamed = 0
for name, ov in old.items():
    nv = new.get(name)
    if nv is None:
        print(f"  [!] ressource supprimee : {name}")
        continue
    if nv != ov:
        remap[ov & 0xFFFFFFFF] = nv & 0xFFFFFFFF
        renamed += 1
remap.update(COLOR_MAP)

print(f"res-> {len(old)} ancien / {len(new)} nouveau, {renamed} IDs bouges, "
      f"{len(remap)} valeurs a reecrire")

if not remap:
    print("aucun ID ne bouge : rien a reecrire")
    sys.exit(0)

LIT = re.compile(r"(-?)(0x[0-9a-fA-F]+)")


def fmt(v):
    """Forme acceptee par smali pour un entier 32 bits."""
    v &= 0xFFFFFFFF
    if v >= 0x80000000:
        return "-0x%x" % (0x100000000 - v)
    return "0x%x" % v


changed_files = 0
changed_lits = 0
for p in SMALI.rglob("*.smali"):
    t = p.read_text(encoding="utf-8", errors="surrogateescape")
    if "0x" not in t:
        continue
    out_lines = []
    file_hit = False
    for line in t.split("\n"):
        if "0x" not in line:
            out_lines.append(line)
            continue
        quotes = line.count('"')
        hits = [0]

        def sub(m, hits=hits):
            neg, hx = m.group(1), m.group(2)
            v = int(hx, 16)
            if neg:
                v = (-v) & 0xFFFFFFFF
            nv = remap.get(v)
            if nv is None:
                return m.group(0)
            hits[0] += 1
            return fmt(nv)
        # ne pas toucher le contenu des chaines de caracteres
        if quotes % 2 == 1 and "const-string" in line:
            out_lines.append(line)
            continue
        new_line = LIT.sub(sub, line)
        if hits[0]:
            changed_lits += hits[0]
            file_hit = True
        out_lines.append(new_line)
    if file_hit:
        p.write_text("\n".join(out_lines), encoding="utf-8", errors="surrogateescape")
        changed_files += 1

print(f"reecrits : {changed_lits} constantes dans {changed_files} fichiers smali")
