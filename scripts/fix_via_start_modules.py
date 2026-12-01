#!/usr/bin/env python3
"""Implante le vrai doInBackground des 13 modules dans l'arbre smali
extrait de ViaProtect_1.0_02h41.apk (package via.android.protection).

Le dex de cet APK (identique a via-keys-signed.apk, sha256
4c06bcda...) contient encore les stubs `return Boolean(false)` qui
provoquent « Process failed - Maybe this application can not be
protected » sur chacune des 13 branches modules (patchz/utama/Rizal*).

La chaine reelle est celle deja utilisee par les branches login :

    unZipIt2 -> manifestchange -> addMyDex -> addProtect
             -> RizalRunTask.getPrefix -> Zipper -> clean
"""
import pathlib
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent
# Racine d'un arbre baksmali (contient via/, com/, ...). Obligatoire :
#   python3 fix_via_start_modules.py /tmp/opencode/via5-fix/smali
if len(sys.argv) < 2:
    raise SystemExit("usage: fix_via_start_modules.py <racine baksmali>")
WORK = pathlib.Path(sys.argv[1])
SMALI = WORK / "via/android/protection"
PATCHZ = SMALI / "patchz/utama"
RUN_TASK = "Lvia/manager/resources/resources/RizalRunTask;"

CLASSES = [
    "RizalCanary",
    "RizalDialog",
    "RizalEmulator",
    "RizalInternet",
    "RizalProxy",
    "RizalRemoveCanary",
    "RizalRemoveProxy",
    "RizalRemoveSoftware",
    "RizalRemoveUpdate",
    "RizalRoot",
    "RizalScreenshot",
    "RizalToast",
    "RizalXposed",
]

METHOD_START = re.compile(
    r"^\.method protected doInBackground\(\[Ljava/lang/String;\)Ljava/lang/Boolean;$"
)


def body(desc: str) -> str:
    return f""".method protected doInBackground([Ljava/lang/String;)Ljava/lang/Boolean;
    .locals 4
    .annotation runtime Ljava/lang/Override;
    .end annotation

    const/4 v0, 0x0

    :try_start_0
    const/4 v1, 0x0

    aget-object v1, p1, v1

    invoke-virtual {{p0, v1}}, {desc}->unZipIt2(Ljava/lang/String;)Z

    move-result v2

    if-eqz v2, :cond_0

    invoke-direct {{p0}}, {desc}->manifestchange()Z

    move-result v2

    if-eqz v2, :cond_0

    invoke-virtual {{p0}}, {desc}->addMyDex()Z

    move-result v2

    if-eqz v2, :cond_0

    invoke-virtual {{p0}}, {desc}->addProtect()Z

    move-result v2

    if-eqz v2, :cond_0

    invoke-static {{v1}}, {RUN_TASK}->getPrefix(Ljava/lang/String;)Ljava/lang/String;

    move-result-object v3

    invoke-virtual {{p0, v3}}, {desc}->Zipper(Ljava/lang/String;)Z

    move-result v0
    :try_end_0
    .catch Ljava/lang/Exception; {{:try_start_0 .. :try_end_0}} :catch_0

    :cond_0
    invoke-virtual {{p0}}, {desc}->clean()Z

    goto :goto_0

    :catch_0
    move-exception v1

    invoke-virtual {{p0}}, {desc}->clean()Z

    :goto_0
    new-instance v1, Ljava/lang/Boolean;

    invoke-direct {{v1, v0}}, Ljava/lang/Boolean;-><init>(Z)V

    return-object v1
.end method"""


def patch(path: pathlib.Path) -> bool:
    text = path.read_text(encoding="utf-8", errors="surrogateescape")
    m = re.search(r"^\.class .*?(L[^;]+;)$", text, re.M)
    if not m:
        raise SystemExit(f"descripteur introuvable: {path}")
    desc = m.group(1)

    lines = text.split("\n")
    starts = [i for i, l in enumerate(lines) if METHOD_START.match(l)]
    if len(starts) != 1:
        raise SystemExit(f"{path}: {len(starts)} doInBackground(String[]) trouve(s)")
    a = starts[0]
    b = next(i for i in range(a + 1, len(lines)) if lines[i].startswith(".end method"))
    old = "\n".join(lines[a:b + 1])
    if "unZipIt2" in old:
        return False  # deja implemente
    if "new-instance v6, Ljava/lang/Boolean;" not in old:
        raise SystemExit(f"{path}: stub inattendu, pas de marqueur Boolean")
    lines[a:b + 1] = body(desc).split("\n")
    path.write_text("\n".join(lines), encoding="utf-8", errors="surrogateescape")
    return True


def main():
    changed = 0
    for name in CLASSES:
        p = PATCHZ / f"{name}.smali"
        if not p.exists():
            raise SystemExit(f"fichier manquant: {p}")
        if patch(p):
            changed += 1
            print(f"patched {p.relative_to(WORK)}")
    print(f"modules implementes: {changed}/{len(CLASSES)}")
    if changed != len(CLASSES):
        sys.exit("certains modules n'ont pas ete patches")


if __name__ == "__main__":
    main()
