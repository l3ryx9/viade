# NEOSHIELD 1.1 — Refonte d'interface + 27 options actives

Application Android de personnalisation / protection d'APK
(`via.android.protection`, libellé lanceur **NEOSHIELD**).

## Contenu de l'archive

| Chemin | Description |
|---|---|
| `NEOSHIELD.apk` | APK final signé **v1 + v2 + v3**, prêt à installer |
| `NEOSHIELD.sha256` | empreinte SHA-256 de l'APK |
| `docs/RAPPORT_LIVRAISON.md` | rapport complet : historique des patchs et des correctifs |
| `scripts/build_neoshield.sh` | pipeline de build en 6 étapes |
| `scripts/*.py` | génération d'UI, hooks smali, remap des IDs R, tests appareil |
| `src/neoshield-ui/` | sources Java de l'UI (particules, page de logs, signature auto) |

> Les keystores (`*.p12`) ne sont **pas** inclus : clés privées, jamais publiées.

## Installation

```bash
adb install -r NEOSHIELD.apk
```

- minSdk 21 / targetSdk 29, libellé lanceur **NEOSHIELD**.
- Sortie de build : `/sdcard/Download/NEOSHIELD/` (sous-dossier `Protection/out/`).
- L'APK produit est **re-signé automatiquement en v1+v2+v3** à la fin du build.

## Refonte d'interface (nouveau dans 1.1)

- Fond noir + **particules bleues animées**.
- Titre 3D **NEOSHIELD** en police **Orbitron** (appliquée à toutes les écritures).
- Bouton **UPLOAD APK** + saisie du chemin.
- Liste des modules en rangée verticale, **effet glassmorphisme**.
- Bouton **BUILD** bleu, fixe en bas, qui suit le scroll.
- **Page de logs** ouverte au lancement du build (retour `◀ BACK`).
- **Toutes les fenêtres / dialogues et les pages « Add Login » partagent le thème.**

## 27 options

13 modules + 9 protections (腾讯御安全, 网易易盾, 360加固, 几维安全, 爱加密,
腾讯乐固, 梆梆加固, Bypass Google Play Protection, Protection) + 2 login +
ressources libres. Voir `docs/RAPPORT_LIVRAISON.md` §5.

## Rebuild

Prérequis : `baksmali`, `aapt2`, `d8`/`javac`, `apksigner`.

```bash
./scripts/build_neoshield.sh     # sort ./NEOSHIELD.apk
```

> `apktool b` n'est pas utilisé (binaires x86-64 sur hôte aarch64) : le lien
> des ressources se fait directement avec `aapt2`.

## Avertissement

Projet fourni à des fins éducatives et de personnalisation. Vous êtes
responsable de l'usage et de la distribution de l'application.
