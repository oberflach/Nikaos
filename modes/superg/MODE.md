# Overlay SUPER+G

Surcouche plein écran avec des cartes déplaçables : enregistreur, volume, ressources,
viseur, notes, applications, image flottante, transparence et flous, mode jeu.

## Qui fait quoi
| Fichier | Rôle |
|---|---|
| `overlay/Overlay.qml` | fenêtre, pastilles du haut, cartes ouvertes et épinglées (réglage `overlay`) |
| `overlay/OverlayCard.qml` | le contenu de chaque carte, choisi par `cardId` |
| `overlay/CrosshairLayer.qml` | viseur, hors de l'overlay pour rester après sa fermeture (réglage `crosshair`) |
| `overlay/StickerPicker.qml`, `singletons/widgetcontrols/StickerPickerController.qml` | choix d'image/GIF (dossier `~/Images/Stickers`) |
| `singletons/system/GameMode.qml` | mode jeu (réglage `gameMode`), décharge aussi des parties du shell |
| `singletons/environment/Vpn.qml` | bouton VPN, seulement si `hardware.vpnConnection` est rempli |
| `scripts/window-transparency-rules.sh` | règles permanentes dans `~/.config/hypr/config/transparency.lua` |
| `scripts/window-transparency.sh` | transparence native de Kitty et Vesktop (jamais l'opacité Hyprland : elle pâlirait le texte) |

## À préserver
- « Flou des fenêtres » (`windowBlur`) et « Flou de la barre et du dock » (`barBlur`) sont
  séparés. Les menus et paramètres du shell (`qs-master`) restent floutés ; seul le mode jeu
  coupe tout. Barre : namespace `quickshell` ; dock : `qs-dock`.
- Cartes proportionnées à leur taille (`bodyScale`, 0,8 à 1,5).
- Le viseur ne doit jamais capter les clics.

## À tester
SUPER+G, déplacer et redimensionner une carte, l'épingler, interrupteurs de flou, viseur.

## Fichiers du mode
- `quickshell/overlay/CrosshairLayer.qml` (modifié)
- `quickshell/overlay/Overlay.qml` (modifié)
- `quickshell/overlay/OverlayCard.qml` (modifié)
- `quickshell/overlay/StickerPicker.qml` (modifié)
- `quickshell/singletons/environment/Vpn.qml` (modifié)
- `quickshell/singletons/system/GameMode.qml` (modifié)
- `quickshell/singletons/widgetcontrols/StickerPickerController.qml` (modifié)
- `scripts/window-transparency-rules.sh` (ajouté)
- `scripts/window-transparency.sh` (ajouté)
