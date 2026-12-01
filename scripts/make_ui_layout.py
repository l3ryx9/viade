#!/usr/bin/env python3
"""Genere la nouvelle interface NEOSHIELD dans l'arbre apktool decode.

- res/layout/activity_main.xml + res/layout-v22/activity_main.xml : reconstruits
  (titre 3D Orbitron, upload, liste verticale glassmorphisme, Build fixe,
  page de logs) en conservant TOUS les ids d'origine.
- drawables/couleurs glassmorphisme bleu.
- thème sombre + texte clair sur les autres layouts.
- assets : Orbitron.ttf + neoshield-sign.p12.

Usage : make_ui_layout.py <racine decode apktool>
"""
import pathlib
import shutil
import sys

if len(sys.argv) < 2:
    raise SystemExit("usage: make_ui_layout.py <racine decode>")

ROOT = pathlib.Path(sys.argv[1])
RES = ROOT / "res"

# (id, texte, vip, onClick)
CHIPS = [
    ("apkV1", "Protection", False, None),
    ("apkV2", "Protection 腾讯御安全", True, None),
    ("apkV4", "Protection 网易易盾", True, None),
    ("apkV5", "Protection 360加固", True, None),
    ("apkV6", "Protection 几维安全", True, None),
    ("apkV7", "Protection 爱加密", True, None),
    ("apkV8", "Protection 腾讯乐固", True, None),
    ("apkV88", "Protection Google加固", True, None),
    ("apkV9", "Protection 梆梆加固", True, None),
    ("apkV3", "Bypass Google Play Protection", True, None),
    ("res0Free", "Shrink Resources", False, None),
    ("res14V1", "Shrink 使困惑 Resource V1", True, None),
    ("res15V2", "Shrink 使困惑 Resource V2", True, None),
    ("deteksi_httpCanary", "Detect HttpCanary", True, None),
    ("dialog_cancelable_true", "Dialog Cancelable", True, None),
    ("deteksi_emulator", "Detect Emulator", True, None),
    ("check_internet", "Check Internet 查看", True, None),
    ("hapus_deteksi_vpn_proxy", "Remove Detect Vpn Proxy", True, None),
    ("hapus_deteksi_httpCanary", "Remove Detect HttpCanary", True, None),
    ("hapus_software_bundling", "Remove Bundling Software", True, None),
    ("hapus_peringatan_pembaruan", "Remove Update AlertDialog", True, None),
    ("sembunyikan_root", "Hide Root", True, None),
    ("anti_screenshots", "Anti Screenshots 查看", True, None),
    ("deteksi_vpn_proxy", "Detect VPN Proxy", True, None),
    ("deteksi_xposed_framework", "Detect Xposed Framework", True, None),
    ("loginv1", "Add Login Expired 简单的", True, "v1"),
    ("loginv2", "Add Login Expired 最好的 V2", True, "v2"),
]


def chip_xml(rid, text, vip, onclick):
    attrs = [
        f'android:id="@id/{rid}"',
        f'android:text="{text}"',
        'android:button="@null"',
        'android:background="@drawable/chip_bg"',
        'android:textColor="@color/chip_text"',
        'android:textSize="14sp"',
        'android:textAllCaps="false"',
        'android:padding="14dip"',
        'android:drawablePadding="8dip"',
        'android:layout_width="match_parent"',
        'android:layout_height="wrap_content"',
        'android:layout_marginBottom="8dip"',
    ]
    if vip:
        attrs.append('android:drawableRight="@drawable/ic_vip"')
    if onclick:
        attrs.append(f'android:onClick="{onclick}"')
    return "                <RadioButton\n                    " + "\n                    ".join(attrs) + " />"


MAIN = """<?xml version="1.0" encoding="utf-8"?>
<FrameLayout xmlns:android="http://schemas.android.com/apk/res/android"
    android:layout_width="match_parent"
    android:layout_height="match_parent"
    android:background="#ff000000">

    <via.android.protection.ui.ParticleView
        android:layout_width="match_parent"
        android:layout_height="match_parent" />

    <LinearLayout
        android:id="@+id/mainContent"
        android:orientation="vertical"
        android:layout_width="match_parent"
        android:layout_height="match_parent"
        android:paddingLeft="16dip"
        android:paddingRight="16dip"
        android:paddingTop="26dip"
        android:paddingBottom="12dip">

        <FrameLayout
            android:layout_width="match_parent"
            android:layout_height="wrap_content"
            android:layout_marginTop="10dip"
            android:layout_marginBottom="18dip">

            <TextView
                android:id="@+id/titleShadow"
                android:text="NEOSHIELD"
                android:textColor="#ff0a1f4d"
                android:textSize="34sp"
                android:textStyle="bold"
                android:letterSpacing="0.14"
                android:gravity="center"
                android:layout_width="wrap_content"
                android:layout_height="wrap_content"
                android:layout_gravity="center"
                android:translationX="3dip"
                android:translationY="4dip" />

            <TextView
                android:id="@+id/titleMain"
                android:text="NEOSHIELD"
                android:textColor="#ffffffff"
                android:textSize="34sp"
                android:textStyle="bold"
                android:letterSpacing="0.14"
                android:gravity="center"
                android:layout_width="wrap_content"
                android:layout_height="wrap_content"
                android:layout_gravity="center" />
        </FrameLayout>

        <EditText
            android:id="@id/apkEdit"
            android:hint="Select an APK"
            android:textColor="#ffffffff"
            android:textColorHint="#66ffffff"
            android:textSize="14sp"
            android:gravity="center"
            android:background="@drawable/glass_input"
            android:padding="14dip"
            android:layout_width="match_parent"
            android:layout_height="wrap_content"
            android:layout_marginBottom="10dip"
            android:inputType="text"
            android:singleLine="true" />

        <TextView
            android:id="@id/apkFile"
            android:text="UPLOAD APK"
            android:textColor="#ffffffff"
            android:textSize="15sp"
            android:textStyle="bold"
            android:gravity="center"
            android:background="@drawable/btn_blue"
            android:padding="14dip"
            android:focusable="false"
            android:layout_width="match_parent"
            android:layout_height="wrap_content"
            android:layout_marginBottom="12dip"
            android:onClick="apkFile" />

        <ScrollView
            android:layout_width="match_parent"
            android:layout_height="0dip"
            android:layout_weight="1"
            android:fillViewport="true">

            <LinearLayout
                android:orientation="vertical"
                android:layout_width="match_parent"
                android:layout_height="wrap_content">

                <via.android.protection.StepLoading
                    android:id="@id/fragment_add_shell_StepLoading"
                    android:orientation="vertical"
                    android:gravity="center"
                    android:visibility="gone"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content" />

                <TableLayout
                    android:id="@id/protect1"
                    android:visibility="gone"
                    android:stretchColumns="2"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content">
                    <TableRow
                        android:layout_width="wrap_content"
                        android:layout_height="wrap_content">
                        <CheckBox
                            android:id="@id/CheckBox_checkVirtual"
                            android:text="Check Emulator"
                            android:textColor="#ffcfdef8"
                            android:layout_width="wrap_content"
                            android:layout_height="wrap_content" />
                        <CheckBox
                            android:id="@id/CheckBox_checkXposed"
                            android:text="Check Root"
                            android:textColor="#ffcfdef8"
                            android:layout_width="wrap_content"
                            android:layout_height="wrap_content" />
                    </TableRow>
                    <TableRow
                        android:layout_width="wrap_content"
                        android:layout_height="wrap_content">
                        <CheckBox
                            android:id="@id/CheckBox_checkRoot"
                            android:text="Check Xposed"
                            android:textColor="#ffcfdef8"
                            android:layout_width="wrap_content"
                            android:layout_height="wrap_content" />
                        <CheckBox
                            android:id="@id/CheckBox_checkVPN"
                            android:text="Check VPN"
                            android:textColor="#ffcfdef8"
                            android:layout_width="wrap_content"
                            android:layout_height="wrap_content" />
                    </TableRow>
                </TableLayout>

                <RadioGroup
                    android:id="@+id/moduleList"
                    android:orientation="vertical"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="4dip">
{chips}
                </RadioGroup>
            </LinearLayout>
        </ScrollView>

        <TextView
            android:id="@id/apkStart"
            android:text="BUILD"
            android:textColor="#ffffffff"
            android:textSize="16sp"
            android:textStyle="bold"
            android:gravity="center"
            android:background="@drawable/btn_blue"
            android:padding="16dip"
            android:focusable="false"
            android:layout_width="match_parent"
            android:layout_height="wrap_content"
            android:layout_marginTop="8dip"
            android:onClick="apkStart" />
    </LinearLayout>

    <via.android.protection.ui.BuildLogPage
        android:id="@+id/buildLogPage"
        android:visibility="gone"
        android:layout_width="match_parent"
        android:layout_height="match_parent" />
</FrameLayout>
"""

CHIP_BG = """<?xml version="1.0" encoding="utf-8"?>
<selector xmlns:android="http://schemas.android.com/apk/res/android">
    <item android:state_checked="true">
        <shape android:shape="rectangle">
            <corners android:radius="14dip" />
            <solid android:color="#552979ff" />
            <stroke android:width="2dip" android:color="#ff4da3ff" />
        </shape>
    </item>
    <item>
        <shape android:shape="rectangle">
            <corners android:radius="14dip" />
            <solid android:color="#22123a6b" />
            <stroke android:width="1dip" android:color="#444da3ff" />
        </shape>
    </item>
</selector>
"""

CHIP_TEXT = """<?xml version="1.0" encoding="utf-8"?>
<selector xmlns:android="http://schemas.android.com/apk/res/android">
    <item android:state_checked="true" android:color="#ffffffff" />
    <item android:color="#ff90caf9" />
</selector>
"""

BTN_BLUE = """<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <corners android:radius="16dip" />
    <gradient android:startColor="#ff1e88e5" android:endColor="#ff0d47a1" android:angle="0" />
    <stroke android:width="1dip" android:color="#664da3ff" />
</shape>
"""

GLASS_INPUT = """<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <corners android:radius="14dip" />
    <solid android:color="#22123a6b" />
    <stroke android:width="1dip" android:color="#444da3ff" />
</shape>
"""

COLORS = """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <color name="colorPrimary">#ff1e88e5</color>
    <color name="colorPrimaryDark">#ff0d47a1</color>
    <color name="colorAccent">#ff4da3ff</color>
    <color name="statusBarColor">#ff000000</color>
    <color name="colorBackground">#ff000000</color>
    <color name="windowBackground">#ff000000</color>
    <color name="dividerColor">#ff37474f</color>
    <color name="colorControlHighlight">#ff4da3ff</color>
    <color name="colorControlNormal">#ff90caf9</color>
</resources>
"""

# Pages « Add Login » (LoginValidate / LoginValidate2)
LOGIN_HEAD = """<?xml version="1.0" encoding="utf-8"?>
<LinearLayout xmlns:android="http://schemas.android.com/apk/res/android"
    android:orientation="vertical"
    android:layout_width="fill_parent"
    android:layout_height="fill_parent"
    android:padding="16dip">

    <TextView
        android:text="NEOSHIELD"
        android:textColor="#ff4da3ff"
        android:textSize="24sp"
        android:textStyle="bold"
        android:letterSpacing="0.14"
        android:gravity="center"
        android:layout_width="fill_parent"
        android:layout_height="wrap_content"
        android:layout_marginTop="18dip" />

    <TextView
        android:text="Create Key Login"
        android:textColor="#ffffffff"
        android:textSize="15sp"
        android:textStyle="bold"
        android:gravity="center"
        android:layout_width="fill_parent"
        android:layout_height="wrap_content"
        android:layout_marginTop="14dip"
        android:layout_marginBottom="12dip" />
"""

LOGIN_FIELD = """
    <EditText
        android:id="@id/{rid}"
        android:hint="{hint}"
        android:textColor="#ffffffff"
        android:textColorHint="#66ffffff"
        android:textSize="13sp"
        android:background="@drawable/glass_input"
        android:padding="12dip"
        android:layout_width="fill_parent"
        android:layout_height="wrap_content"
        android:layout_marginBottom="10dip" />
"""

LOGIN_BTN = """
    <Button
        android:id="@id/{rid}"
        android:text="{text}"
        android:textColor="#ffffffff"
        android:textSize="13sp"
        android:textStyle="bold"
        android:background="@drawable/btn_blue"
        android:layout_width="fill_parent"
        android:layout_height="wrap_content"{extra} />
"""

LOGIN_TAIL = """
    <TextView
        android:id="@id/rizal_key"
        android:textColor="#ff9be7ff"
        android:textSize="13sp"
        android:textStyle="bold"
        android:gravity="center"
        android:layout_width="fill_parent"
        android:layout_height="wrap_content"
        android:layout_marginTop="12dip" />
</LinearLayout>
"""


def login_xml(with_device):
    s = LOGIN_HEAD
    s += LOGIN_FIELD.format(rid="hari", hint="Write day here example 01")
    s += LOGIN_FIELD.format(rid="bulan", hint="Write month here example 02")
    s += LOGIN_FIELD.format(rid="tahun", hint="Write year here example 2000")
    if with_device:
        s += LOGIN_FIELD.format(rid="dvc", hint="Paste Device ID")
    s += LOGIN_BTN.format(rid="nol", text="Create now", extra="")
    s += LOGIN_BTN.format(rid="satu", text="Copy KEY",
                          extra='\n        android:layout_marginTop="10dip"')
    s += LOGIN_TAIL
    return s



def main():
    chips = "\n".join(chip_xml(*c) for c in CHIPS)
    layout = MAIN.format(chips=chips)

    for d in ("layout", "layout-v22"):
        p = RES / d / "activity_main.xml"
        p.write_text(layout, encoding="utf-8")
        print("layout ->", p)

    dr = RES / "drawable"
    (dr / "chip_bg.xml").write_text(CHIP_BG, encoding="utf-8")
    (dr / "btn_blue.xml").write_text(BTN_BLUE, encoding="utf-8")
    (dr / "glass_input.xml").write_text(GLASS_INPUT, encoding="utf-8")
    col = RES / "color"
    col.mkdir(exist_ok=True)
    (col / "chip_text.xml").write_text(CHIP_TEXT, encoding="utf-8")
    print("drawables + color/chip_text.xml")

    (RES / "values" / "colors.xml").write_text(COLORS, encoding="utf-8")
    print("colors.xml")

    # app_name -> NEOSHIELD
    s = RES / "values" / "strings.xml"
    t = s.read_text(encoding="utf-8")
    if "<string name=\"app_name\">NEOSHIELD</string>" not in t:
        t2 = t.replace("<string name=\"app_name\">ViaProtect</string>",
                       "<string name=\"app_name\">NEOSHIELD</string>")
        assert t2 != t, "app_name introuvable"
        s.write_text(t2, encoding="utf-8")
        print("strings.xml -> NEOSHIELD")
    else:
        print("strings.xml deja NEOSHIELD")

    # theme sombre (AlertDialog, ecrans login/settings)
    st = RES / "values" / "styles.xml"
    t = st.read_text(encoding="utf-8")
    if 'parent="@android:style/Theme.Material.Light.DarkActionBar"' in t:
        t2 = t.replace('parent="@android:style/Theme.Material.Light.DarkActionBar"',
                       'parent="@android:style/Theme.Material"')
        assert t2 != t, "theme parent introuvable"
        st.write_text(t2, encoding="utf-8")
        print("styles.xml -> Theme.Material (sombre)")
    elif 'parent="@android:style/Theme.Material.Dark"' in t:
        # Theme.Material.Dark n'existe pas dans AOSP : Theme.Material est deja sombre
        t2 = t.replace('parent="@android:style/Theme.Material.Dark"',
                       'parent="@android:style/Theme.Material"')
        st.write_text(t2, encoding="utf-8")
        print("styles.xml -> Theme.Material (sombre)")
    else:
        print("styles.xml deja en Theme.Material")

    # pages Add Login (validate / validate2)
    (RES / "layout" / "validate.xml").write_text(login_xml(False), encoding="utf-8")
    (RES / "layout" / "validate2.xml").write_text(login_xml(True), encoding="utf-8")
    print("validate.xml + validate2.xml -> theme NEOSHIELD")

    # autres layouts : texte clair + accents rose -> bleu + separateurs
    n = 0
    for p in list((RES / "layout").glob("*.xml")) + list((RES / "layout-v22").glob("*.xml")):
        if p.name == "activity_main.xml":
            continue
        t = p.read_text(encoding="utf-8")
        o = t
        t = t.replace('android:textColor="#ff3c4042"', 'android:textColor="#ffcfdef8"')
        t = t.replace('android:textColorHint="#ff3c4042"', 'android:textColorHint="#88cfdef8"')
        t = t.replace('#ffe91e63', '#ff1e88e5')
        t = t.replace('android:background="#77000000"', 'android:background="#332979ff"')
        if p.name == "dialog_main.xml":
            t = t.replace('<RelativeLayout android:orientation="vertical"',
                          '<RelativeLayout android:background="#ff000000" android:orientation="vertical"')
        if t != o:
            p.write_text(t, encoding="utf-8")
            n += 1
    print(f"autres layouts recolorises : {n}")

    # assets
    assets = ROOT / "assets"
    (assets / "fonts").mkdir(parents=True, exist_ok=True)
    src_font = pathlib.Path(__file__).resolve().parent / "fonts" / "Orbitron.ttf"
    if not src_font.exists():
        src_font = pathlib.Path("/root/projets/via5/mfx/assets/fonts/Orbitron.ttf")
    shutil.copy(src_font, assets / "fonts" / "Orbitron.ttf")
    shutil.copy(pathlib.Path(__file__).resolve().parent / "keystore" / "neoshield-sign.p12",
                assets / "neoshield-sign.p12")
    print("assets : fonts/Orbitron.ttf + neoshield-sign.p12")

    # manifeste : pas de force-dark (design explicitement sombre)
    mf = ROOT / "AndroidManifest.xml"
    t = mf.read_text(encoding="utf-8")
    if "forceDarkAllowed" not in t:
        t = t.replace("<application ", '<application android:forceDarkAllowed="false" ', 1)
        mf.write_text(t, encoding="utf-8")
        print("manifest : forceDarkAllowed=false")


if __name__ == "__main__":
    main()
