#!/usr/bin/env python3
"""Test end-to-end du BUILD NEOSHIELD sur l'appareil.

Recalcule les coordonnees a chaque etape (la liste deroule, Termux vole le focus).
Usage : python3 test_build.py [chemin_apk]
"""
import html
import re
import subprocess
import sys
import time

PKG = "via.android.protection"
APK = sys.argv[1] if len(sys.argv) > 1 else "/sdcard/Download/test-lab.apk"


def sh(cmd, timeout=60):
    return subprocess.run(["adb", "shell", cmd], capture_output=True,
                          text=True, timeout=timeout).stdout


def dump():
    sh("uiautomator dump /sdcard/u.xml >/dev/null 2>&1")
    raw = sh("cat /sdcard/u.xml")
    nodes = []
    for n in re.findall(r"<node[^>]*/>", raw):
        rid = re.search(r'resource-id="([^"]*)"', n).group(1)
        txt = html.unescape(re.search(r'text="([^"]*)"', n).group(1))
        b = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', n)
        if not b:
            continue
        x1, y1, x2, y2 = map(int, b.groups())
        nodes.append((rid, txt, (x1 + x2) // 2, (y1 + y2) // 2))
    return nodes


def front():
    return sh("dumpsys window 2>/dev/null | grep mCurrentFocus")


def focus_app():
    """Ramene NEOSHIELD au premier plan (Termux/WhatsApp volent le focus)."""
    for _ in range(6):
        if PKG in front():
            return True
        sh("input keyevent KEYCODE_HOME")
        time.sleep(1)
        sh(f"am start -n {PKG}/.MainActivity >/dev/null 2>&1")
        time.sleep(3)
    return PKG in front()


def find(nodes, suffix, text=None):
    for rid, txt, x, y in nodes:
        if rid.endswith("/" + suffix) or rid.endswith(suffix):
            if text is None or text in txt:
                return x, y
    return None


def tap(x, y):
    sh(f"input tap {x} {y}")


def wait_text(marker, tries=14):
    for _ in range(tries):
        time.sleep(2)
        for rid, txt, x, y in dump():
            if marker in txt:
                return True
    return False


def main():
    if not focus_app():
        print("[FAIL] NEOSHIELD ne reste pas au premier plan")
        return 1
    print("[ok] app au premier plan")

    nodes = dump()
    pos = find(nodes, "apkEdit")
    if not pos:
        print("[FAIL] champ apkEdit introuvable")
        return 1
    tap(*pos)
    time.sleep(1.2)
    sh("input keyevent KEYCODE_MOVE_END")
    sh(";".join(["input keyevent KEYCODE_DEL"] * 60))   # vide le champ
    # adb input text : l'espace doit etre ecrit %s
    sh("input text " + APK.replace(" ", "%s"))
    time.sleep(1)
    sh("input keyevent KEYCODE_ESCAPE")     # ferme le clavier
    time.sleep(1)

    if not focus_app():
        print("[FAIL] focus perdu apres saisie")
        return 1

    nodes = dump()
    radio = find(nodes, "apkV1")
    if radio:
        tap(*radio)
        time.sleep(1)

    nodes = dump()
    build = find(nodes, "apkStart")
    if not build:
        print("[FAIL] bouton BUILD introuvable")
        return 1
    print(f"[...] tap BUILD {build}")
    tap(*build)

    if not wait_text("NEOSHIELD BUILD"):
        print("[FAIL] page de logs pas ouverte")
        for rid, txt, x, y in dump():
            if txt:
                print("   ", txt[:70].replace("\n", " / "))
        return 1
    print("[ok] page de logs ouverte")

    # attendre la fin du build
    done = wait_text("termine", tries=30)
    print("[ok] build termine" if done else "[??] fin de build non vue (timeout)")

    for rid, txt, x, y in dump():
        if txt:
            print("   |", txt[:100].replace("\n", " / "))

    back = None
    for rid, txt, x, y in dump():
        if "BACK" in txt:
            back = (x, y)
    if back:
        tap(*back)
        time.sleep(2)
        nodes = dump()
        if find(nodes, "apkStart"):
            print("[ok] BACK retourne a l'ecran principal")
        else:
            print("[FAIL] BACK ne retourne pas a l'ecran principal")
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
