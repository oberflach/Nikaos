# Tablette, tactile et matériel

Mode tablette, rotation de l'écran, clavier tactile et options propres à certaines machines.

## Qui fait quoi
| Fichier | Rôle |
|---|---|
| `guide/general/GeneralHardwareSection.qml` | les réglages (clé `hardware`) |
| `singletons/environment/TabletMode.qml`, `watchers/tabletmode.sh` | détection du mode tablette |
| `singletons/environment/ScreenOrientation.qml`, `watchers/apply_orientation.sh` | rotation |
| `singletons/environment/VirtualKeyboard.qml`, `watchers/touch_keyboard.py` | clavier tactile |
| `syspanel/*`, `network/NetworkControls.qml` | boutons du panneau système |
| `scripts/conservation_mode.sh` | limite de charge batterie |
| `scripts/integrations.sh`, `integrations/vesktop-transparency.css` | réglages d'autres applications en un clic |

## À préserver
- Tout est désactivé par défaut, détecte si le matériel existe et ne lance rien sinon.
- `VirtualKeyboard.qml` lance `~/.local/share/nikaos-touch/wvkbd-mobintl` s'il existe, sinon
  celui du système. `touch_keyboard.py` envoie ses signaux **au clavier modifié seulement**
  (ils tueraient le clavier d'origine), demande le groupe `input`, en mode tablette uniquement.
- Le clavier s'ouvre quand on touche un champ de texte, pas à chaque focus ; ▼ le ferme et
  il faut un double toucher pour le rouvrir ; il part avec la fenêtre. Un seul à la fois.
- Les blocs hyprgrass restent protégés par `if hl.plugin and hl.plugin.hyprgrass` : un appel
  non protégé a déjà laissé la session sans aucun raccourci.

## Hors du mode
Le correctif du clavier, les gestes hyprgrass et leur mode d'emploi sont dans `extras/touch/`
du dépôt Nikaos. Ils ne voyagent pas avec le mode et rien n'est compilé automatiquement.

## Fichiers du mode
- `quickshell/guide/general/GeneralHardwareSection.qml` (modifié)
- `quickshell/network/NetworkControls.qml` (modifié)
- `quickshell/singletons/environment/ScreenOrientation.qml` (modifié)
- `quickshell/singletons/environment/TabletMode.qml` (modifié)
- `quickshell/singletons/environment/VirtualKeyboard.qml` (modifié)
- `quickshell/syspanel/SystemPanelQuickActions.qml` (modifié)
- `quickshell/syspanel/SystemPanelSliders.qml` (modifié)
- `quickshell/watchers/apply_orientation.sh` (ajouté)
- `quickshell/watchers/tabletmode.sh` (ajouté)
- `quickshell/watchers/touch_keyboard.py` (ajouté)
- `scripts/conservation_mode.sh` (ajouté)
- `scripts/integrations.sh` (ajouté)
- `scripts/integrations/vesktop-transparency.css` (ajouté)
