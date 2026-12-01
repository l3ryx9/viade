#!/usr/bin/env python3
"""Corrige protect/dump/R.run() : cree le dossier de sortie avant d'ecrire.

Symptome constate sur l'appareil (SM-A556B, 2026-11-30) pour les 9 options
« Protection » (apkV2/apkV3/apkV4/apkV5/apkV6/apkV7/apkV8/apkV9/apkV88) :

    java.io.FileNotFoundException:
      /storage/emulated/0/ViaProtect/Protection/out/<nom>_unsigned.apk:
      open failed: ENOENT (No such file or directory)
        at via.android.protection.utilsz.ZipOut.<init>(ZipOut.java:74)
        at via.android.protection.protection.ApkSecurity.<init>(...)
        at protect.dump.R.run(R.java:99)

`R.run()` construit le chemin de sortie mais ne cree jamais le dossier
`<ext>/ViaProtect/Protection/out/`. Les modules (`RizalRunTask`) et les flux
« free » font, eux, un `mkdirs()` ; d'ou des modules OK et des protections KO.

Le correctif insere, juste apres le calcul du chemin, un
`new File(chemin).getParentFile().mkdirs()`. Il ajoute aussi la trace de
l'exception dans le `catch` (au lieu d'un `return-void` muet) pour que
logcat donne l'etape en echec.

Usage :
    python3 fix_via_protection_outdir.py <racine baksmali>
"""
import pathlib
import sys

if len(sys.argv) < 2:
    raise SystemExit("usage: fix_via_protection_outdir.py <racine baksmali>")

R = pathlib.Path(sys.argv[1]) / "protect/dump/R.smali"
text = R.read_text(encoding="utf-8", errors="surrogateescape")

ANCHOR = """    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v5

    :try_start_36
"""

MKDIRS = """    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v5

    new-instance v0, Ljava/io/File;

    invoke-direct {v0, v5}, Ljava/io/File;-><init>(Ljava/lang/String;)V

    invoke-virtual {v0}, Ljava/io/File;->getParentFile()Ljava/io/File;

    move-result-object v0

    invoke-virtual {v0}, Ljava/io/File;->mkdirs()Z

    :try_start_36
"""

OLD_CATCH = """:catch_c5
    move-exception v0

    return-void"""

NEW_CATCH = """:catch_c5
    move-exception v0

    invoke-virtual {v0}, Ljava/lang/Exception;->printStackTrace()V

    const-string v1, "VPX"

    invoke-virtual {v0}, Ljava/lang/Exception;->toString()Ljava/lang/String;

    move-result-object v2

    invoke-static {v1, v2}, Landroid/util/Log;->e(Ljava/lang/String;Ljava/lang/String;)I

    return-void"""

changed = False

if "getParentFile()Ljava/io/File;" in text:
    print("mkdirs deja present dans R.run()")
elif text.count(ANCHOR) == 1:
    text = text.replace(ANCHOR, MKDIRS)
    changed = True
    print("R.run(): ajout du mkdirs du dossier de sortie")
else:
    raise SystemExit("ancre introuvable dans R.run() (build inattendu)")

if "VPX" in text and "Exception;->toString()" in text:
    print("trace d'exception deja presente dans R.run()")
elif text.count(OLD_CATCH) == 1:
    text = text.replace(OLD_CATCH, NEW_CATCH)
    changed = True
    print("R.run(): trace de l'exception ajoutee au catch")
else:
    raise SystemExit("catch de R.run() introuvable (build inattendu)")

if changed:
    R.write_text(text, encoding="utf-8", errors="surrogateescape")
print("OK ->", R)
