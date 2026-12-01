#!/usr/bin/env bash
# Build complet NEOSHIELD :
#   1. ressources (make_ui_layout.py) dans l'arbre apktool decode
#   2. dex principal : baksmali de l'APK livre + patchs UI (patch_ui_smali.py)
#   3. ressources recompilees avec aapt2 (compile + link)
#   4. remap des IDs de ressources dans le smali (sync_r_ids.py) -> dex final
#   5. injection classes.dex + classes2.dex (UI Java + apksig v3)
#   6. zipalign + signature v1+v2+v3
set -euo pipefail

cd "$(dirname "$0")"
BASE=/root/projets/via5
DECODE=/tmp/opencode/via5-ui/decode
SRC_APK=$BASE/ViaProtect_1.0_02h41-fixed.apk
FRAMEWORK=/root/.local/share/apktool/framework/1.apk
WORK=/tmp/opencode/neoshield-build
OUT=$BASE/NEOSHIELD.apk

rm -rf "$WORK"
mkdir -p "$WORK"

echo "[1/6] ressources + layouts"
python3 "$BASE/make_ui_layout.py" "$DECODE"

echo "[2/6] dex principal (baksmali + patchs smali)"
mkdir -p "$WORK/smali"
baksmali d "$SRC_APK" -o "$WORK/smali"
# l'apksig embarque dans l'APK source est v1+v2 seulement (sans V3) :
# il est inutilise par le code applicatif -> on le remplace par notre copie
# (dans classes2.dex) qui supporte la signature V3.
rm -rf "$WORK/smali/com/android/apksig"
python3 "$BASE/patch_ui_smali.py" "$WORK/smali"

echo "[3/6] aapt2 compile + link"
aapt2 compile --dir "$DECODE/res" -o "$WORK/res.zip"
aapt2 link -o "$WORK/base-unsigned.apk" \
  --manifest "$DECODE/AndroidManifest.xml" \
  -I "$FRAMEWORK" \
  -A "$DECODE/assets" \
  --min-sdk-version 21 --target-sdk-version 29 \
  --version-code 1 --version-name 1.0 \
  --warn-manifest-validation \
  "$WORK/res.zip"

echo "[4/6] remap des IDs R + smali final"
python3 "$BASE/sync_r_ids.py" "$SRC_APK" "$WORK/base-unsigned.apk" "$WORK/smali"
smali a "$WORK/smali" -o "$WORK/classes.dex"

echo "[5/6] injection des dex"
mkdir -p "$WORK/apk"
cp "$WORK/base-unsigned.apk" "$WORK/apk/base.apk"
cd "$WORK/apk"
cp "$WORK/classes.dex" classes.dex
cp "$BASE/neoshield-ui/classes2.dex" classes2.dex
zip -q -u base.apk classes.dex classes2.dex
# fichiers annexes de l'APK d'origine (decode/unknown)
if [ -d "$DECODE/unknown" ]; then
  (cd "$DECODE/unknown" && find . -type f -print0 | while IFS= read -r -d '' f; do
     mkdir -p "$WORK/apk/$(dirname "$f")"
     cp "$f" "$WORK/apk/$f"
   done)
  (cd "$WORK/apk" && find NOTICE com -type f | zip -q -u base.apk -@)
fi
cd - >/dev/null

echo "[6/6] zipalign + signature"
zipalign -p -f 4 "$WORK/apk/base.apk" "$WORK/apk/aligned.apk"
apksigner sign \
  --ks "$BASE/keystore/via-patched.p12" --ks-key-alias viapatched \
  --ks-pass pass:viapatched2026 --key-pass pass:viapatched2026 \
  --out "$OUT" "$WORK/apk/aligned.apk"
apksigner verify --verbose "$OUT" | head -12
zipalign -c -v 4 "$OUT" | tail -1
echo "---"
sha256sum "$OUT"
ls -la "$OUT"
