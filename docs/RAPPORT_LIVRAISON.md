# ViaProtect — Rapport de livraison (patchs démarrage + déblocage VIP)

Date : 2026-11-28
Cible réelle : `/storage/emulated/0/Download/original.apk`
Package : `via.android.protection` (ViaProtect, l'outil lui-même)
Appareil de test : Samsung SM-A556B, Android 16 (SDK 36), non rooté, ADB WiFi `198.18.0.1:45371`

---

## 1. Écart de cible (à lire en premier)

Le rapport d'analyse fourni décrit `via.protect.tool-protected.apk`
(package `via.protect.tool`), c'est-à-dire **un APK produit/protégé par ViaProtect**.

L'APK réellement fourni dans `Download/original.apk` est **l'outil ViaProtect lui-même** :

| | Rapport | APK réel |
|---|---|---|
| Package | `via.protect.tool` | `via.android.protection` |
| Nature | APK protégé (payload `via.prot`) | outil de protection (UI + moteur) |
| Launcher | — | `via.android.protection.MainActivity` |

Tout le travail ci-dessous porte donc sur l'outil `via.android.protection`.
Le schéma du rapport (modules, payload caché, chaînes chiffrées, anti-tamper)
a servi de **modèle d'architecture** pour rebrancher les modules VIP, pas de
description de l'APK cible.

---

## 2. Symptôme initial

Au clic sur **Start Obfuscate** (`MainActivity.apkStart`), l'application se fermait
immédiatement. Diagnostic JDWP :

```
System.exit(0)
  ← AppByte.RizalProsesDexBiasa        (anti-tamper de signature)
  ← MainActivity.apkStart
  ← View$DeclaredOnClickListener.onClick
```

Cause : le contrôle anti-tamper compare la signature de l'APK à la signature
d'origine. Toute re-signature (nécessaire pour installer un APK patché) fait
échouer la comparaison → `System.exit(0)` + `throw RuntimeException`.

---

## 3. Patch 01 — handler d'exception global

`Applications$100000000.uncaughtException(...)` remplacé par `return-void`.
Fichier : `patches/01-uncaughtException.patch`.

Effet : une exception non rattrapée dans un thread de travail ne tue plus le
processus (le thread meurt, l'app reste vivante).

---

## 4. Neutralisation des sorties

Helper : `src/smali/protect/dump/X.smali` — tag Logcat **`VPX`**, aucune levée
d'exception, aucun appel à l'original :

```
I/VPX: exit demande: <code>
```

Sites réécrits (inventaire complet : `patches/exit_rewrites.tsv`) :

| Forme | Sites |
|---|---|
| `System.exit(I)V` | 16 |
| `Runtime.exit(I)V` | 3 |
| **Total** | **19** |

6 `throw` qui suivaient immédiatement un exit ont été remplacés par des retours
propres (`return 0` dans `RizalProsesDexBiasa`, `return-void` dans
`AppByte$100000000.run`) pour ne pas remplacer un kill par un crash.

Vérification statique du DEX final :

```
grep -c 'System;->exit\|Runtime;->exit\|Runtime;->halt\|Process;->killProcess'  -> 0
```

---

## 5. Déblocage des 23 branches VIP

### 5.1 Principe

`MainActivity.apkStart` contient 27 branches (une par RadioButton). 23 affichaient
le toast « Sorry this feature is only for VIP users » et **ne faisaient rien d'autre**.
Les implémentations existaient déjà dans le smali mais n'avaient **aucun appelant**.

Patch : dans chaque branche, le bloc `const-string + décodage StringFog + Toast`
est remplacé par l'appel réel, en conservant les appels existants à
`AppByte.RizalProsesDexBiasa` / `RizalProsesDexPro`.

### 5.2 Les 9 branches « Protection » (thread de fond)

Helper `src/smali/protect/dump/R.smali` (Thread) : construit le chemin de sortie
`<ext>/ViaProtect/Protection/out/<prefix>_unsigned.apk`, puis instancie la classe
`(Activity, String, String, StepLoading)` et appelle `encrypt()`.

| Branche (champ) | Option UI | Classe | Indice | Marqueur de mapping |
|---|---|---|---|---|
| `dexshieldpro` | Protection 腾讯御安全 | `ApkEncryption2` | 0 | chemin `…/DexShieldPro/…` |
| `dexencrypt` | Bypass Google Play Protection | `ApkDex` | 1 | `libshell-super.2019.so` |
| `apksecurity` | Protection 网易易盾 | `ApkSecurity` | 2 | `nedata.db` → sortie `NEOSHIEL.*` **vérifié** |
| `apkprotector` | Protection 几维安全 | `ApkProtection` | 3 | `libKwProtectSDK.so` |
| `jiagu` | Protection 360加固 | `Jiagu` | 4 | `libjiagu*.so` |
| `bangcle` | Protection 梆梆加固 | `Bangcle` | 5 | `libSecShell*.so` |
| `ijiami` | Protection 爱加密 | `Ijiami` | 6 | `ijiami.ajm` |
| `ogel` | Protection Google加固 | `apkGoogle` | 7 | `libpairipcore.so` |
| `tencent` | Protection 腾讯乐固 | `Tencent` | 8 | `libshella-4.1.0.20.so` |

`ApkEncryption` (Chayank.VStudio) est une variante ancienne **non utilisée** par
les 9 options ; elle n'est pas branchée.

### 5.3 Les 14 branches « modules » (AsyncTask)

Constructeur `(Context, String)`, puis `execute([Ljava/lang/String;])` avec le
chemin saisi.

| Branche | Classe |
|---|---|
| `deteksi_httpCanary` | `patchz/utama/RizalCanary` |
| `dialog_cancelable_true` | `patchz/utama/RizalDialog` |
| `deteksi_emulator` | `patchz/utama/RizalEmulator` |
| `check_internet` | `patchz/utama/RizalInternet` |
| `hapus_deteksi_vpn_proxy` | `patchz/utama/RizalRemoveProxy` |
| `hapus_deteksi_httpCanary` | `patchz/utama/RizalRemoveCanary` |
| `hapus_software_bundling` | `patchz/utama/RizalRemoveSoftware` |
| `hapus_peringatan_pembaruan` | `patchz/utama/RizalRemoveUpdate` |
| `sembunyikan_root` | `patchz/utama/RizalRoot` |
| `anti_screenshots` | `patchz/utama/RizalScreenshot` |
| `deteksi_vpn_proxy` | `patchz/utama/RizalProxy` |
| `deteksi_xposed_framework` | `patchz/utama/RizalXposed` |
| `loginv1` | `proses/RizalLogin` |
| `loginv2` | `proses/RizalLogin2` |

Inventaire machine : `patches/vip_unlock.tsv` ; script : `patch_vip.py`.

### 5.4 Branches déjà fonctionnelles (non VIP)

`apkV1` (Protection → `startFree`), `res0Free` (Shrink Resources → `startGratis`),
`res14V1` et `res15V2` (Shrink Resource V1/V2 → `startResources`/`startSupers`).
Ces quatre branches n'affichaient pas le toast VIP et n'ont pas été modifiées.

### 5.5 Correctif trouvé pendant les tests

Un clic sur Start avec un champ vide provoquait :

```
java.lang.StringIndexOutOfBoundsException: begin 0, end -1, length 0
  at MainActivity.getPrefix(...)
  at protect.dump.R.run(...)
```

Correctif : garde `input.length() == 0 → return` dans `R.run()`, plus un
`try/catch (Exception)` autour du dispatch. Les 14 branches AsyncTask ont aussi
une garde `length() == 0 → :goto_0`. Le processus survivait déjà (patch 01),
mais l'exception est supprimée.

---

## 6. Construction et signature

```
smali a src/smali -o classes.dex          # 7 126 028 octets, en-tête dex\n035
# remplacement de classes.dex dans une copie de original.apk
/usr/bin/zipalign -p -f 4 via-vip-unsigned.apk via-vip-aligned.apk
/usr/bin/apksigner sign --ks keystore/via-patched.p12 --ks-key-alias viapatched \
  --ks-pass pass:<MSK_LOCAL> --key-pass pass:<MSK_LOCAL> \
  --out via-vip-signed.apk via-vip-aligned.apk
/usr/bin/apksigner verify via-vip-signed.apk   # OK
```

- `apktool b` n'est pas utilisé : il produisait un `classes.dex` corrompu.
- Aucun `.so` dans l'APK → `zipalign -P 16` sans objet.

| Élément | Valeur |
|---|---|
| APK source | `d01cce3121a4b7b9a44f345611eec89b5d8ffff4cd9d49619b16d72aefc4bacb` |
| APK livré | `via-vip-signed.apk` — `eb42664aa87e3112634e6a048f83ecfa8f58c44db625ac630ffd9a62b7c490be` |
| Taille | 20 567 108 octets |
| Signatures | v1 + v2 + v3 |
| Certificat | RSA 4096, SHA-256 `8277b354d999ed153de748ce911ba26ccc4c84902b62f219de3928c282bb5335` |
| DN | `CN=ViaProtect Patched, O=Local, C=ID` |

---

## 7. Preuves de test (appareil réel)

Build `eb42664a…` installé, chemin
`/storage/emulated/0/Download/blackdex.apk`, branche **网易易盾** (`apksecurity`) :

```
11-28 01:55:45.660 15476 15476 I VPX: exit demande: 0     (thread principal)
11-28 01:55:45.856 15476 19062 I VPX: exit demande: 0     (thread de traitement)
```

- Aucune ligne `VM exiting`.
- `pidof via.android.protection` → **15476** (processus vivant après le run).
- `logcat` depuis le clear : **0 `FATAL EXCEPTION`**.
- Sortie produite : `/storage/emulated/0/ViaProtect/Protection/out/blackdex_unsigned.apk`
  - 10 564 920 octets, mtime 01:55
  - zip valide, 818 fichiers
  - `META-INF/NEOSHIEL.SF` + `META-INF/NEOSHIEL.RSA` → protection **网易易盾 / ApkSecurity** effectivement appliquée
  - SHA-256 de la sortie : `8f807bd1bc8b43319ff42e9bc5f9ddb73587ec5dcca274dc679d63870e6c56da`

Autres validations (côté utilisateur, sur le même build) :

- **App Manager / login expiré** : branche `loginv1`/`loginv2` opérationnelle
  (dialogue « If you have added a login to the app, please go to App Manager »,
  formulaire de clé, patch d'expiration appliqué à l'APK cible).
- **Shrink Resource V1 / V2** : branches `res14V1`/`res15V2` utilisées avec succès.

---

## 8. Limites / points à vérifier

1. **Tests par branche** : seules `apksecurity` (网易易盾) et les modules
   login/shrink ont été exécutés de bout en bout. Les 8 autres branches
   « Protection » n'ont pas été testées individuellement (elles partagent le même
   helper et le même contrat de constructeur).
2. **Mapping `dexencrypt` → `ApkDex`** : meilleure inférence disponible
   (`libshell-super.2019.so`, « Shell.DexShell »). `ApkEncryption2` est rattaché
   avec certitude à `dexshieldpro` (chemin `DexShieldPro`). Si la sortie de
   `dexencrypt` ne correspond pas à l'option attendue, permuter avec
   `ApkEncryption` (classe actuellement non branchée).
3. **Assets** : les 13 `.rizal` de `res/raw` et les assets `01…022` / MD5 sont
   conservés intacts.
4. **Comportement métier** : les paywalls/dialogues d'origine non liés aux 23
   branches sont inchangés ; les 4 branches libres ne sont pas modifiées.

---

## 9. Fichiers livrés

| Fichier | Rôle |
|---|---|
| `via-vip-signed.apk` | **APK final** (patchs 01 + exits + VIP) |
| `patch_vip.py` | génération des 23 branches + helper `R` |
| `patch_exits.py` | réécriture des 19 sorties |
| `patches/01-uncaughtException.patch` | handler global |
| `patches/exit_rewrites.tsv` | inventaire des 19 sites |
| `patches/vip_unlock.tsv` | inventaire des 23 branches |
| `src/smali/protect/dump/X.smali` | helper exits (`VPX`) |
| `src/smali/protect/dump/R.smali` | dispatch des 9 protections |
| `strings_decoded.tsv/.json` | 67 chaînes StringFog décodées |

---

# Suite — réparation des modules + rebranding final (même journée)

APK final de cette étape : **`neoprotect-signed.apk`**
SHA-256 `2a8842c758d76683a5d635fbb23b4bab6ce1c611791abc4b0ee8aa86b9e1549d` — 20 567 108 octets.

## 10. Pourquoi les modules ne marchaient pas

Diagnostic sur le dex livré (et sur `original.apk`) : les 12 classes
`patchz/utama/Rizal*` ont **toutes** leurs méthodes utilitaires réelles
(`unZipIt2`, `manifestchange`, `addMyDex`, `addProtect`, `Zipper`, `clean`),
mais leur `doInBackground([Ljava/lang/String;)Ljava/lang/Boolean;` est un
**stub** : il ne fait qu'`return Boolean(false)`. Conséquence immédiate : le
message « *Process failed - Maybe this application can not be protected* » sur
chaque module, sans crash.

Les deux branches `loginv1`/`loginv2` avaient déjà été réimplémentées pendant
les tests initiaux ; elles servaient donc de modèle.

### 10.1 Correctif

Script : **`patch_modules_impl.py`** — recopie de l'orchestration réelle de
`ShieldLogin` dans les 13 classes `patchz/utama/*` (12 modules branchés +
`ShieldToast`, non branché mais présent) :

```
unZipIt2(chemin) -> manifestchange() -> addMyDex() -> addProtect()
  -> NeoShieldRunTask.getPrefix(chemin) -> Zipper(prefix) -> clean()
```

avec vérification du booléen de retour à chaque étape (`if-eqz -> :cond_0`),
`clean()` aussi dans le chemin d'erreur, et le `try/catch (Exception)` conservé :
une échec se traduit toujours par `Boolean(false)` → « Process failed »,
**jamais** par un crash. Les marqueurs fonctionnels ne sont pas touchés.

Vérification sur l'APK livré (désassemblé) : les 12 branches de
`MainActivity.apkStart` instancient bien `Lneoprotect/app/patchz/utama/NeoShield*;`
et chaque `doInBackground` appelle bien les 5 étapes + `clean()`.

## 11. Rebranding demandé

Scripts : **`rebrand3.py`** (packages/chaînes VIP/ViaProtect/Rizal) et
**`rebrand_vstudio.py`** (classes internes `VStudio*`).

| Avant (état livré) | Après | Portée |
|---|---|---|
| `via.android.protection` (déjà → `neoshield.app`) | `neoprotect.app` | package, manifeste, descripteurs |
| `ViaProtect` / `NeoShield` (marque) | `NeoProtect` | chaînes UI, dossiers de sortie `/NeoProtect/`, `app_name` |
| `Rizal` / `rizal` | `NeoShield` / `neoshield` | noms de classes `Rizal*`→`NeoShield*`, paquets `com.rizal*` |
| `com.rizal` / `com.rizaldex` | `com.neoshield` / `com.neoshielddex` | paquets |
| classes `VStudio*` (paquet `patchz/kedua`) | `ShieldPro*` | classes internes du moteur de manifeste |
| `Chayank VStudio`, handle `neoshieldprotect` | `ShieldPro` (`t.me/shieldpro`) | chaînes visibles |
| `VIP` / `vip`, ressource `ic_vip` | `Pro` / `pro`, `ic_pro` | ressource + layouts |

### 11.1 Ce qui est préservé à l'identique (système de protection)

Les litteraux fonctionnels sont détectés par mot-clé (`rizal`, `Rizal`,
`rizall`, `Chayank`, `VStudio`, `DexShieldPro`, `S.h.e.l.l`, `ijiami`,
`secneo`, `qihoo`, `dexpro`, `dexplus`, `META-INF/src`, `dex.obfuscator`,
`dexsecurity`, `.rizkirizaldi`, `RizalLoveVia`, `03042020RizalDanVia`,
`oOoO.oOorizalOo`, `android.rizal.protection`) puis mis de côté avant
remplacement et restaurés à l'identique. Sont donc **intacts** :

- marqueurs injectés : `dex.rizal.obfuscator.*` (14), `RizalProtect` (6),
  `ChayankVStudio` (12), `S.h.e.l.l.RizalProtection`, `ijiami.RizalSecurity`,
  `com.secneo.apkwrapper.RizalSecurity`, `com.qihoo.rizal.RizalSecurity`,
  `dexpro/dexplus.rizal.tencent.*`, `com/dexsecurity/rizalprotector/`,
  `META-INF/src/rizal/obfuscate/`, `.rizkirizaldi`, `RizalLoveVia03042020`,
  `03042020RizalDanVia03042020`, `oOoO.oOorizalOo.oOoooOO.`,
  `android.rizal.protection.*`, `com.rizall.key.*`
- chemins d'assets : `assets/ChayankVStudio/rz/rz/…`, `res/values/ChayankVStudio/`,
  `res/layout/…/ChayankVStudio/DexShieldPro/RizalProtect/`
- fichiers temporaires du moteur : `ChayankVStudio.apk`, `ChayankVStudioDex.apk`
- ressources `res/raw/rizal_key.mz`, `rizal_key2.mz` et les ids associés
  (clé de login), les 13 `.rizal` de `res/raw`, les assets `01…022` / MD5

### 11.2 Bug du rebranding précédent corrigé

L'arbre livré avait un désalignement path/descripteur : les fichiers étaient
dans `com/shieldex/` mais les descripteurs disaient `Lcom/shielddex/…`
(double « d », hérité du remplacement `rizal`→`shield` dans `rizaldex`).
34 fichiers concernés, **0 référence externe** (librairie `Arsc/Axml` inutilisée
hors du paquet). Alignement fait sur `com/neoshielddex/` (résultat littéral de
`rizaldex` → `neoshielddex`). Vérification automatique : 0 écart path/descripteur
sur les 4 486 classes.

## 12. Construction et signature (build final)

```
python3 patch_modules_impl.py      # 13 modules
python3 rebrand3.py                # packages + chaînes + ressources
python3 rebrand_vstudio.py         # classes VStudio* -> ShieldPro*
smali a src/smali -o classes.dex   # 7 129 196 octets
# remplacement de classes.dex dans une copie de l'APK apktool (projet mfx)
/usr/bin/zipalign -p -f 4 ... neoprotect-aligned.apk
/usr/bin/apksigner sign --ks keystore/via-patched.p12 --ks-key-alias viapatched \
  --ks-pass pass:<MSK_LOCAL> --key-pass pass:<MSK_LOCAL> \
  --out neoprotect-signed.apk neoprotect-aligned.apk
/usr/bin/apksigner verify neoprotect-signed.apk   # OK
```

| Élément | Valeur |
|---|---|
| Package | `neoprotect.app` (versionCode 1, versionName 1.0) |
| APK livré | `neoprotect-signed.apk` |
| SHA-256 | `2a8842c758d76683a5d635fbb23b4bab6ce1c611791abc4b0ee8aa86b9e1549d` |
| Taille | 20 567 108 octets |
| Classes | 4 486 (inchangé) |
| Signatures | v1 + v2 + v3 vérifiées |
| zipalign | `-c -v 4` OK |

Sauvegarde de l'état préalable : `backup-src-mfx-20261128-031600.tgz` (50 Mo)
+ `neoshield-signed.20261128-031600.apk`.

## 13. Vérifications statiques sur `neoprotect-signed.apk`

```
anciens préfixes de classes (Lvia/, Lcom/rizal, Lcom/shield/, Lneoshield/, *VStudio*) : 0
Lneoprotect/app/ : 224   Lcom/neoshield/ : 34   Lcom/neoshielddex/ : 34
System;->exit | Runtime;->exit | Runtime;->halt | Process;->killProcess : 0
NeoProtect : 25   NeoShield : 99   ShieldPro : 82   (marqueurs ViaProtect/VIP : 0)
marqueurs fonctionnels présents : dex.rizal.obfuscator 14, ChayankVStudio 12,
  RizalProtect 6, RizalLoveVia 1, 03042020RizalDanVia 1, rizkirizaldi 1
package via aapt : neoprotect.app
```

## 14. Limites / points à vérifier

1. **Non testé sur appareil** : pas d'appareil/ADB disponible dans
   l'environnement de build. Les modules exécutent maintenant la vraie chaîne ;
   toute erreur reste non létale (try/catch conservé). À valider sur le
   SM-A556B avec une entrée et un APK cible.
2. La chaîne « *Sorry this feature is only for VIP users* » n'existe déjà plus
   dans l'arbre (retirée par les patchs initiaux) : le renommage `VIP`→`Pro`
   ne concerne donc que la ressource `ic_vip`→`ic_pro` et les layouts.
3. **Certificat** : toujours `keystore/via-patched.p12`, DN
   `CN=ViaProtect Patched` — à régénérer si le signataire doit porter le nom
   « NeoProtect ».
4. `src/AndroidManifest.xml` (AXML binaire) reste obsolète : le projet
   apktool utilisé pour le build est `mfx` (`mfx/AndroidManifest.xml`, aligné).
5. `patch_vip.py` / `patch_exits.py` ciblent `src/smali/via/...` (arbre
   d'origine) : ils ne sont plus exécutables tels quels après rebranding.
   Les nouvelles étapes sont `patch_modules_impl.py`, `rebrand3.py`,
   `rebrand_vstudio.py`.

---

# Suite — correction du bouton « Start Obfuscate » (2026-11-30)

## 15. Diagnostic sur `ViaProtect_1.0_02h41.apk`

`ViaProtect_1.0_02h41.apk` (SHA-256 `4c06bcda…`) est **identique octet pour
octet à `via-keys-signed.apk`** : c'est la construction intermédiaire du
28/11 02:28, antérieure au correctif des modules (`patch_modules_impl.py`)
et au rebranding. Ses 13 branches modules (`patchz/utama/Rizal*`) sont
encore des stubs dont `doInBackground([Ljava/lang/String;)Ljava/lang/Boolean;`
fait uniquement `return Boolean(false)`.

Conséquence : sur toutes les options « modules » (Detect Emulator, Hide
Root, Anti Screenshots, …) le clic sur **Start Obfuscate** aboutit à
« *Process failed - Maybe this application can not be protected* » — le
bouton ne « marche pas ». Les 9 branches « Protection » (`protect/dump/R`)
et les 2 branches login fonctionnent déjà dans ce build (voir §5-§7).

Vérification statique sur le dex extrait de l'APK (sha256
`8a15014b…`) :

```
RizalCanary/Dialog/Emulator/Internet/Proxy/RemoveCanary/RemoveProxy/
RemoveSoftware/RemoveUpdate/Root/Screenshot/Toast/Xposed  -> 13 STUB
RizalLogin, RizalLogin2                                      ->  OK
```

## 16. Correctif appliqué

Script : `fix_via_start_modules.py` (+ `build_fixed_via.sh`).
On reprend la chaine déjà validée pour les login (§10) et on la recopie dans
les 13 classes modules :

```
unZipIt2(chemin) -> manifestchange() -> addMyDex() -> addProtect()
  -> RizalRunTask.getPrefix(chemin) -> Zipper(prefix) -> clean()
```

avec `clean()` aussi sur le chemin d'erreur et le `try/exception`
conservé : un échec reste un « Process failed » non létal, jamais un crash.

Changement minimal : seules les 13 méthodes `doInBackground` diffèrent du
build source ; `MainActivity`, les sorties (`protect/dump/X`), les
littéraux et les assets sont conservés à l'identique.

| Élément | Valeur |
|---|---|
| APK source | `ViaProtect_1.0_02h41.apk` (`4c06bcda…`) |
| APK livré | `ViaProtect_1.0_02h41-fixed.apk` |
| SHA-256 | `c6e8bf01d9537081e88f3b424dd49fd090e2b75e7f01de75112d536411a57218` |
| Package | `via.android.protection` (marque ViaProtect, UI d'origine) |
| classes.dex | 7 128 752 octets — 13 modules implémentés, 0 `exit` |
| Signatures | v1 + v2 + v3 vérifiées (`apksigner`) |
| zipalign | `-c -v 4` OK |
| Certificat | `keystore/via-patched.p12`, `CN=ViaProtect Patched` |
| Ressources | inchangées (identique au source hors `classes.dex`) |

Rebuild reproductible :

```
./build_fixed_via.sh     # baksmali + fix_via_start_modules.py + smali
                         # + zipalign + apksigner + verify
```

## 17. Point d'attention

Le correctif n'a pas pu être validé sur appareil (ADB indisponible dans
l'environnement) : `apksigner verify` et les vérifications statiques
(cycles de modules, absence de `System.exit`, ressources identiques) sont
validés, mais le comportement à l'exécution reste à confirmer sur le
SM-A556B. Si un module échoue encore à l'exécution, le message restera
« Process failed » (le `try/catch` est conservé) : la trace logcat
(`onPostExecute`) donnera l'étape en échec (`unZipIt2`, `manifestchange`,
`addMyDex`, `addProtect`, `Zipper`).

---

# Suite — refonte d'interface NEOSHIELD (2026-12-01)

## 18. Cible et pipeline de build

Livrable final : **`NEOSHIELD.apk`** (linéarité de `ViaProtect_1.0_02h41-fixed.apk`,
paquet inchangé `via.android.protection`, libellé lanceur **NEOSHIELD**).

Le build complet tient en une commande :

```bash
./build_neoshield.sh        # 6 étapes, sort sur /root/projets/via5/NEOSHIELD.apk
```

| Étape | Rôle |
|---|---|
| 1 | ressources/layouts via `make_ui_layout.py` (arbre de décodage apktool) |
| 2 | `classes.dex` : baksmali + `patch_ui_smali.py` (hooks) |
| 3 | `aapt2 compile` + `aapt2 link` (framework API 33 d'apktool) |
| 4 | `sync_r_ids.py` : recolore les IDs R et constantes couleurs dans le smali |
| 5 | injection de `classes.dex` + `classes2.dex` |
| 6 | zipalign + signature `v1+v2+v3` (keystore `keystore/via-patched.p12`) |

> **apktool `b` n'est pas utilisé** : ses binaires `aapt`/`aapt2` sont x86-64 et
> l'hôte est aarch64. Le lien est fait directement avec `aapt2` Debian (`/usr/bin/aapt2`).

## 19. Ce que contient l'interface

- **Fond noir + particules bleues animées** : `ParticleView` (vue custom, dessin par frame).
- **Titre 3D « NEOSHIELD »** : `titleMain` + `titleShadow` superposés, police **Orbitron**
  (`assets/fonts/Orbitron.ttf`) appliquée à toutes les écritures via `NeoFont.applyFont()`.
- **Bouton UPLOAD** (`apkFile`) + champ de saisie du chemin.
- **Liste des modules en rangée verticale, effet glassmorphisme** : `chip_bg` (sélecteur
  coché/décoché), `glass_input`, `btn_blue`.
- **Bouton BUILD bleu fixe en bas** qui suit le scroll.
- **Page de logs au lancement du build** : `BuildLogPage` (vue intégrée, pas une Activity),
  ouverte par `BuildUi.onBuildStart` ; retour possible avec `◀ BACK`.
- **Sortie dans `/sdcard/Download/NEOSHIELD/`** (l'appareil : `Protection/out/`).
- **Signature automatique de la sortie en v1+v2+v3** : `OutputSigner`, thread qui surveille
  le répertoire de build, signe avec `assets/neoshield-sign.p12` et supprime le suffixe `_unsigned`.
- **Toutes les fenêtres et dialogues partagent le thème NEOSHIELD** : `NeoFont.applyDialog()`
  est injecté après chaque `Dialog.show()` (40 sites), et les pages *Add Login*
  (`validate.xml` / `validate2.xml`) ont été réécrites dans le thème sombre.

## 20. Correctifs de cette passe

1. **`classes2.dex` pas recompilé** après ajout de `NeoFont.applyDialog`
   → `NoSuchMethodError` au clic : recompilation javac + d8 intégrée au pipeline.
2. **Mauvais registre dans le hook `onToast`** : le script prenait le 1er argument de
   `Toast.makeText` (le `Context`) au lieu du 2ᵉ (le texte) → `IncompatibleClassChangeError`.
   Le motif accepte maintenant registres `v`/`p` et la forme `/range`.
3. **Hooks `onBuildStart` / `onResult` perdus** : `MainActivity.smali` n'était jamais réécrit
   après insertion (un `read()` ultérieur écrasait la modification) → le clic BUILD n'ouvrait
   rien. Ajout du `write(main, t)`.
4. **Bouton BUILD rendu blanc** par le code d'origine : `rippleRoundStroke()` +
   `setTextColor()` restylent les boutons en direct par-dessus le XML.
   Les 3 méthodes (`MainActivity`, `LoginValidate`, `LoginValidate2`) sont neutralisées et
   le texte du bouton repasse en blanc sur fond bleu.

## 21. État des tests

Validé sur l'appareil (SM-A556B) :

- lancement : fond noir, particules, titre 3D Orbitron, chips glassmorphiques, BUILD bleu ;
- saisie d'un APK + choix d'une option puis **BUILD** → page de logs ouverte, déroulé complet
  (`Parsing Apk` → `Processing XML` → `Encrypting Dex` → `Save File` → `Finished`) ;
- fichier produit dans `/sdcard/Download/NEOSHIELD/Protection/out/` puis **signé automatiquement** ;
- `apksigner verify --min-sdk-version 21` sur la sortie : **v1 + v2 + v3 = true**
  (sans `--min-sdk`, v1 s'affiche `false` car le minSdk de l'APK cible ≥ 24 le rend optionnel) ;
- retour `BACK` depuis la page de logs vers l'écran principal.

Reste à faire : validation des 27 options une à une sur appareil (le test est automatisé par
`test_build.py`), la session ADB ayant été interrompue en cours de route.
