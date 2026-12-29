# Verrouillage, flous, SUPER+G (état de la 2.8.2)

## Fichiers (sous `src/`)
`quickshell/lock/{VideoLock,LockBackdrop}.qml`,
`quickshell/guide/display/DisplayLockscreen{State,Tab}.qml`,
`quickshell/overlay/OverlayCard.qml`, `scripts/window-transparency-rules.sh`,
`assets/languages/{en,fr}.json`.

## À préserver
- `VideoLock.qml` appelle `Window.window.update()` à chaque image : la vidéo est
  dans une source de flou cachée, sans cela le verrouillage tombe à 1-2 images/s.
- `LockBackdrop.qml` interroge `dpmsStatus` et met en pause les vidéos (verrou et
  bureau) quand l'écran est éteint.
- Deux curseurs : `lockscreen.wallpaperBlur` et `lockscreen.promptBlur`.
- SUPER+G : « Flou des fenêtres » (`windowBlur`) et « Flou de la barre et du
  dock » (`barBlur`) séparés. Les menus et paramètres du shell (`qs-master`)
  restent toujours floutés ; seul le mode jeu coupe tout.
  Barre : namespace `quickshell` ; dock : `qs-dock`.
- Cartes SUPER+G proportionnées à leur taille (`bodyScale`, 0,8 à 1,5).

## À tester
Fluidité du verrouillage avec un fond animé, pause écran éteint, interrupteur du
flou de la barre, redimensionnement des cartes à la souris.
