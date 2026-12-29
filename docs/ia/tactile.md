# Clavier tactile et gestes (état de la 2.8.2)

## Fichiers
- `src/quickshell/singletons/environment/VirtualKeyboard.qml` : lance le clavier
  compilé `~/.local/share/nikaos-touch/wvkbd-mobintl` s'il existe, sinon celui
  du système ; couleurs Entrée / fermer suivant le thème.
- `src/quickshell/watchers/touch_keyboard.py` : signale les touchers et les
  changements de fenêtre (RTMIN+1 à +3), **au clavier modifié seulement** (ces
  signaux tueraient le clavier d'origine). Demande le groupe `input`. Lancé en
  mode tablette uniquement.
- `extras/touch/` : correctif wvkbd (v0.21.1), gestes hyprgrass, chargeur du
  plugin, mode d'emploi. L'installeur ne les pose pas.

## À préserver
- Le clavier s'ouvre quand on touche un champ de texte, pas à chaque focus ;
  ▼ le ferme et il faut un double toucher pour le rouvrir ; il part avec la
  fenêtre. Un seul clavier à la fois (les anciens sont tués).
- Les blocs hyprgrass restent protégés par `if hl.plugin and hl.plugin.hyprgrass` :
  un appel non protégé a déjà laissé la session sans aucun raccourci.

## Pas fait
Aucun réglage dédié dans les Paramètres ; rien n'est compilé automatiquement.
