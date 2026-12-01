#!/usr/bin/env python3
"""Patchs smali de l'interface NEOSHIELD (a lancer apres les2 correctifs precedents).

1. onCreate (toutes activites)      -> BuildUi.applyFont apres setContentView
2. MainActivity.apkStart            -> BuildUi.onBuildStart (ouvre la page de logs)
3. MainActivity.apkBuild            -> BuildUi.onResult (message de resultat)
4. StepLoading.setStepStatus        -> BuildUi.onStep (etape dans les logs)
5. protect/dump/R.run               -> onEngineStart / onEngineDone / onEngineError
6. Toast.makeText partout            -> BuildUi.onToast (toutes les sorties)
7. chemins /ViaProtect/*            -> /Download/NEOSHIELD/*
8. textes visibles ViaProtect       -> NEOSHIELD (sauf la cle crypto « ViaProtect key »)

Usage : patch_ui_smali.py <racine baksmali>
"""
import pathlib
import re
import sys

if len(sys.argv) < 2:
    raise SystemExit("usage: patch_ui_smali.py <racine baksmali>")

ROOT = pathlib.Path(sys.argv[1])
UI = "Lvia/android/protection/ui/BuildUi;"
report = []


def read(p):
    return p.read_text(encoding="utf-8", errors="surrogateescape")


def write(p, t):
    p.write_text(t, encoding="utf-8", errors="surrogateescape")


def first_instruction_insert(text, header_regex, instruction, label):
    """Insere `instruction` avant la premiere instruction de la methode dont
    l'en-tete matche header_regex."""
    m = re.search(header_regex, text, re.M)
    if not m:
        raise SystemExit(f"[FAIL] {label} : en-tete de methode introuvable")
    # premiere instruction apres l'en-tete
    pos = m.end()
    for line in text[pos:].split("\n"):
        stripped = line.lstrip()
        if re.match(r"(invoke-|const|move-|new-instance|iget-|iput-|sget-|sput-|return|check-cast|goto|if-|throw|neg-|add-|sub-|mul-|div-|rem-|and-|or-|xor|shl-|shr-|ushr-|cmp-|monitor|packed-switch|fill-array)", stripped):
            indent = line[:len(line) - len(stripped)]
            return text[:pos] + indent + instruction + "\n\n" + text[pos:]
        pos += len(line) + 1
    raise SystemExit(f"[FAIL] {label} : aucune instruction apres l'en-tete")


# ---------------------------------------------------------------- 1. onCreate
n_font = 0
for p in ROOT.rglob("*.smali"):
    t = read(p)
    if ";->setContentView(I)V" not in t:
        continue
    super_line = re.search(r"^\.super (.+)$", t, re.M)
    if not super_line or super_line.group(1) != "Landroid/app/Activity;":
        continue

    def rep(m, _p=p):
        return (m.group(0) + "\n\n    invoke-static {" + m.group(1) + "}, " + UI
                + "->applyFont(Landroid/content/Context;)V")

    t2, k = re.subn(
        r"^[ \t]*invoke-virtual \{(p0|v\d+), v\d+\}, [^;]+;->setContentView\(I\)V",
        rep, t, flags=re.M)
    if k:
        write(p, t2)
        n_font += k
        report.append(f"applyFont      : {p.relative_to(ROOT)} ({k})")
if n_font == 0:
    raise SystemExit("[FAIL] aucun setContentView() Activity patche")

# ---------------------------------------------------------------- 2. apkStart
main = ROOT / "via/android/protection/MainActivity.smali"
t = read(main)
OLD = """    const/4 v5, 0x0

    iget-object v0, p0, Lvia/android/protection/MainActivity;->dexshield:Landroid/widget/RadioButton;"""
NEW = """    invoke-static {p0}, """ + UI + """->onBuildStart(Landroid/app/Activity;)V

    const/4 v5, 0x0

    iget-object v0, p0, Lvia/android/protection/MainActivity;->dexshield:Landroid/widget/RadioButton;"""
if t.count(OLD) != 1:
    raise SystemExit(f"[FAIL] apkStart ancre ({t.count(OLD)})")
t = t.replace(OLD, NEW)
report.append("onBuildStart   : MainActivity.apkStart")

# --------------------------------------------------------------- 3. apkBuild
t = first_instruction_insert(
    t,
    r"^\.method public static apkBuild\(Landroid/content/Context;Ljava/lang/String;\)V$",
    "invoke-static {p1}, " + UI + "->onResult(Ljava/lang/String;)V",
    "apkBuild")
write(main, t)                      # persiste onBuildStart + onResult
report.append("onResult       : MainActivity.apkBuild")

# ------------------------------------------------------- 4. setStepStatus
step = ROOT / "via/android/protection/StepLoading.smali"
ts = read(step)
ts = first_instruction_insert(
    ts,
    r"^\.method public setStepStatus\(II\)V$",
    "invoke-static {p1, p2}, " + UI + "->onStep(II)V",
    "setStepStatus")
write(step, ts)
report.append("onStep         : StepLoading.setStepStatus")

# ------------------------------------------------------------------ 5. R.run
r = ROOT / "protect/dump/R.smali"
tr = read(r)
tr = first_instruction_insert(
    tr,
    r"^\.method public run\(\)V$",
    "invoke-static {}, " + UI + "->onEngineStart()V",
    "R.run")

OLD_OK = """    :goto_d0
    return-void"""
NEW_OK = """    :goto_d0

    invoke-static {}, """ + UI + """->onEngineDone()V

    return-void"""
if tr.count(OLD_OK) != 1:
    raise SystemExit(f"[FAIL] R.run fin OK ancre ({tr.count(OLD_OK)})")
tr = tr.replace(OLD_OK, NEW_OK)

OLD_ERR = """    invoke-static {v1, v2}, Landroid/util/Log;->e(Ljava/lang/String;Ljava/lang/String;)I

    return-void"""
NEW_ERR = """    invoke-static {v1, v2}, Landroid/util/Log;->e(Ljava/lang/String;Ljava/lang/String;)I

    invoke-static {v0}, """ + UI + """->onEngineError(Ljava/lang/Throwable;)V

    return-void"""
if tr.count(OLD_ERR) != 1:
    raise SystemExit(f"[FAIL] R.run catch ancre ({tr.count(OLD_ERR)})")
tr = tr.replace(OLD_ERR, NEW_ERR)
write(r, tr)
report.append("onEngine*      : protect/dump/R.run (debut/fin/catch)")

# --------------------------------------------------------- 6. Toast.makeText
n_toast = 0
# makeText(Context, CharSequence, int) : 2e registre = le texte.
# Les registres peuvent etre vN ou pN, la forme /range est aussi acceptee.
pat_toast = re.compile(
    r"^([ \t]*)invoke-static(/range)? \{([^}\n]+)\}, "
    r"Landroid/widget/Toast;->makeText\(Landroid/content/Context;Ljava/lang/CharSequence;I\)"
    r"Landroid/widget/Toast;", re.M)


def rep_toast(m):
    if m.group(2):                      # /range : {v0 .. v2} -> texte = 2e registre
        bounds = [r.strip() for r in m.group(3).split("..")]
        if len(bounds) != 2:
            return m.group(0)
        base = re.match(r"([vp])(\d+)", bounds[0])
        if not base:
            return m.group(0)
        text_reg = f"{base.group(1)}{int(base.group(2)) + 1}"
    else:
        regs = [r.strip() for r in m.group(3).split(",")]
        if len(regs) < 3:
            return m.group(0)           # forme inattendue : ne pas toucher
        text_reg = regs[1]              # makeText(Context, texte, duree)
    return (m.group(1) + "invoke-static {" + text_reg + "}, " + UI
            + "->onToast(Ljava/lang/CharSequence;)V\n\n" + m.group(0))


for p in ROOT.rglob("*.smali"):
    t = read(p)
    if "Toast;->makeText" not in t:
        continue
    t2, k = pat_toast.subn(rep_toast, t)
    if k:
        write(p, t2)
        n_toast += k
if n_toast == 0:
    raise SystemExit("[FAIL] aucun Toast.makeText patche")
report.append(f"onToast        : {n_toast} Toast.makeText")

# ------------------------------------------------------- 7. chemins de sortie
n_path = 0
for p in ROOT.rglob("*.smali"):
    t = read(p)
    if '"/ViaProtect' not in t:
        continue
    t2, k = re.subn(r'"/ViaProtect', '"/Download/NEOSHIELD', t)
    if k:
        write(p, t2)
        n_path += k
if n_path == 0:
    raise SystemExit("[FAIL] aucun chemin /ViaProtect trouve")
report.append(f"chemins        : {n_path} const-string /ViaProtect -> /Download/NEOSHIELD")

# ------------------------------------- 8b. tout .show() de dialog -> police
n_show = 0
pat_show = re.compile(
    r"^([ \t]*)(invoke-(?:virtual|super)) \{(v\d+|p\d+)\}, (L[^;]+;)->show\(\)V$", re.M)


def rep_show(m):
    if m.group(4) == "Landroid/widget/Toast;":
        return m.group(0)
    return (m.group(0) + "\n\n" + m.group(1) + "invoke-static {" + m.group(3)
            + "}, Lvia/android/protection/ui/NeoFont;->applyDialog(Ljava/lang/Object;)V")


for p in ROOT.rglob("*.smali"):
    t = read(p)
    if ";->show()V" not in t:
        continue
    t2 = pat_show.sub(rep_show, t)
    if t2 != t:
        n_show += sum(1 for m in pat_show.finditer(t)
                      if m.group(4) != "Landroid/widget/Toast;")
        write(p, t2)
if n_show == 0:
    raise SystemExit("[ aucun Dialog.show() trouve ]")
report.append(f"applyDialog    : {n_show} show() de dialogs (police + theme)")

# ------------------------------------------------------ 8. textes visibles
n_txt = 0
DISPLAY = [
    ("Files are stored in folder ViaProtect", "Files are stored in folder NEOSHIELD"),
    ("a folder ViaProtect", "a folder NEOSHIELD"),
    ('"ViaProtect\\nCopyright', '"NEOSHIELD\\nCopyright'),
]
for p in ROOT.rglob("*.smali"):
    t = read(p)
    o = t
    for old, new in DISPLAY:
        t = t.replace(old, new)
    if t != o:
        write(p, t)
        n_txt += 1
report.append(f"textes visibles: {n_txt} fichiers rebrandes (cle crypto preservee)")

# ---------------------------------- 9. neutraliser le restylage programmatique
# rippleRoundStroke() remet les boutons en blanc/gris (theme d'origine clair)
# par-dessus le XML : on vide les 3 methodes pour laisser nos styles NEOSHIELD.
n_nop = 0
pat_rrs = re.compile(
    r"(\.method private rippleRoundStroke\(Landroid/view/View;IIDDI\)V\n"
    r"    \.registers \d+\n)(?:.*?)(\.end method)", re.S)
for rel in ("via/android/protection/MainActivity.smali",
            "via/android/protection/LoginValidate.smali",
            "via/android/protection/LoginValidate2.smali"):
    p2 = ROOT / rel
    t2 = read(p2)
    t3, k = pat_rrs.subn(lambda m: m.group(1) + "\n    return-void\n\n" + m.group(2),
                         t2, count=1)
    if k != 1:
        raise SystemExit(f"[FAIL] rippleRoundStroke introuvable dans {rel}")
    write(p2, t3)
    n_nop += 1
report.append(f"rippleRoundStroke: {n_nop} methodes neutralisees (fond XML conserve)")

# texte du bouton BUILD : gris fonce -> blanc
main_t = read(main)
OLD_TXT = "    const v1, -0x9e9e9f"
NEW_TXT = "    const v1, -0x1"
if main_t.count(OLD_TXT) != 1:
    raise SystemExit(f"[FAIL] setTextColor BUILD ancre ({main_t.count(OLD_TXT)})")
main_t = main_t.replace(OLD_TXT, NEW_TXT)
write(main, main_t)
report.append("setTextColor     : BUILD gris -> blanc")

print("patchs smali appliques :")
for line in report:
    print("  -", line)
print("OK ->", ROOT)
