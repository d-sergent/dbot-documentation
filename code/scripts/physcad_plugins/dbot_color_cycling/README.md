# D-Bot Color Cycling (Plugin PhysCAD)

Plugin natif PhysCAD permettant de coloriser visuellement les pieces, sous-ensembles, corps ou familles D-Bot (style *Component Color Cycling* de Fusion 360), directement depuis la barre d'outils PhysCAD.

## Installation (Mode Developpeur)

1. Dans PhysCAD, verifier que **Preferences > Labs > Third-party plugins** est active.
2. Aller dans **Preferences > Plugins > Developer: load from folder...** et selectionner ce dossier :
   `/Users/Shared/Mon Google Drive Physique/Documentation/code/scripts/physcad_plugins/dbot_color_cycling`
3. Approuver les permissions demandees (`model.read`, `model.write`, `view`, `ui`).
4. Cliquer sur le bouton **D-Bot Color Cycling** dans la barre d'outils PhysCAD.

Toute sauvegarde de `main.js`, `panel.html`, `panel.js` ou `plugin.json` est rechargee automatiquement par PhysCAD.

## Modes disponibles

- **Pieces** (`component`, defaut) : une couleur distincte par composant metier (remonte automatiquement au-dessus des conteneurs generiques `Component 1` et s'arrete sous les dossiers racine `01_...` a `11_...`).
- **Sous-ens.** (`folder`) : une couleur par dossier racine (`01_Carenages_et_Plastron` .. `11_Electronique_et_Supports`).
- **Corps** (`body`) : une couleur par corps (utile sur les pieces multi-corps comme `Plastron_Ventral_Torse`).
- **Familles** (`family`) : code couleur semantique D-Bot (Carenages `#2a9d8f`, Structure Alu `#3b82f6`, TPU `#f97316`, RobStride `#dc2626`, Batteries `#eab308`, Electronique `#22c55e`, Visserie `#94a3b8`, Autres `#a855f7`).

## Garantie d'integrite materiaux et masses

Des tests empiriques sur PhysCAD `v0.9.48` ont montre que :
- `appearance.edit` appele sur plusieurs corps de materiaux differents ecrase le materiau physique et la masse des corps suivants.
- `body.update` (`props.color`) n'est pas affiche au rendu 3D lorsqu'un materiau est assigne.
- **`appearance.edit` appele strictement corps par corps (`bodies: [bodyId]`)** preserve a 100 % le materiau, la densite, la masse et la couleur d'origine (`bodyProps.color`) tout en restant rapide (~6.4 ms/corps mesure en onglet vierge).

Le bouton **Restaurer l'origine** supprime en un clic toutes les apparences prefixees `DBot-CC:` (~5 ms). Chaque execution peut aussi etre annulee en une etape via `Cmd+Z`.

> Pensez a cliquer **Restaurer l'origine** (ou `Cmd+Z`) avant d'enregistrer le fichier `.physcad`.
