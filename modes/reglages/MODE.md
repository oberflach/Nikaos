# Réglages écran et performances

Trois réglages ajoutés aux Paramètres.

## Qui fait quoi
| Réglage | Fichiers |
|---|---|
| Position d'un écran secondaire (`display.monitors[nom].position`) | `guide/display/DisplayMainState.qml`, `DisplayMonitorCard.qml` |
| Espacement des fenêtres | `guide/general/GeneralGapsSection.qml`, `scripts/gaps_toggle.sh` (SUPER+U) |
| Options de performance (`performance.reducedMotion`, `staticWallpapers`) | `guide/general/GeneralPerformanceSection.qml` |

## À préserver
- Les positions sont écrites par description d'écran dans `~/.config/hypr/config/monitor-positions.lua`.
- L'espacement vit dans `~/.config/hypr/config/settings.lua`, pas dans `settings.json`, et
  s'applique par `hyprctl eval`, **sans** `hyprctl reload` (qui effacerait les opacités de SUPER+G).

## À tester
Changer la position d'un second écran, l'espacement, puis SUPER+U deux fois.

## Fichiers du mode
- `quickshell/guide/display/DisplayMainState.qml` (modifié)
- `quickshell/guide/display/DisplayMonitorCard.qml` (modifié)
- `quickshell/guide/general/GeneralGapsSection.qml` (modifié)
- `quickshell/guide/general/GeneralPerformanceSection.qml` (modifié)
- `scripts/gaps_toggle.sh` (ajouté)
