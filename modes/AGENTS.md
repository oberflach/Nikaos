# Les modes de Nika Mode, pour une IA

Lis cette page, puis **seulement** le `MODE.md` du mode concerné.

## Principe
- `original/` : Serpantinum avec l'identité Nikaos, sans les nouveautés. Ne jamais le modifier.
- `modes/<id>/` : une nouveauté. `mode.json` (nom, description, liste des fichiers),
  `base/` (copie du fichier d'origine), `new/` (le fichier avec le mode), `MODE.md`.
- Le shell qui tourne = `original/` + les modes activés, fusionnés (`git merge-file`).
  Les chemins sont relatifs à `original/` (`quickshell/...`, `scripts/...`).

## Mode ajouté, désactivé, incompatible
- Un fichier propre à un mode a, dans `original/`, un remplaçant vide
  (« Empty stand-in ») quand le reste du shell le nomme : c'est son `base/`.
- Incompatible : `base/` ne correspond plus à `original/`. Réparer = recopier le fichier
  d'origine actuel dans `base/`, puis reporter les changements du mode dans `new/`.

## Règles
- Changer le moins possible les fichiers d'origine : nouveau code dans de nouveaux fichiers.
- Gros modes (une nouveauté entière), pas un mode par réglage.
- Tout ce que la personne peut changer est un réglage cliquable.
- Aucun chemin personnel en dur, aucune télémétrie, textes visibles traduisibles.
- Un mode peut être envoyé à quelqu'un : `MODE.md` doit suffire à le comprendre, sans
  rien de personnel.

## Les modes
| Dossier | Sujet |
|---|---|
| [fonds-ecran](fonds-ecran/MODE.md) | sélecteur de fonds, recherche, fonds animés, écran de verrouillage |
| [superg](superg/MODE.md) | overlay SUPER+G, mode jeu, transparence |
| [tactile](tactile/MODE.md) | tablette, clavier tactile, matériel |
| [barre-widgets](barre-widgets/MODE.md) | nuances, GPU, widgets |
| [reglages](reglages/MODE.md) | écrans, espacement, performances |
| [aide-raccourcis](aide-raccourcis/MODE.md) | fiche des raccourcis |

`quickshell/singletons/theme/ThemeBackend.qml` est modifié par deux modes (fonds-ecran et
barre-widgets), à des endroits différents.

Les autres dossiers sont des modes créés ou reçus depuis : lis leur `MODE.md`.

## Adapter un mode à un autre Linux
Les modes ont été écrits sous Arch avec Hyprland. Ailleurs :
- pars des informations « Ce PC » données au début de la conversation ;
- `needs` dans `mode.json` liste les programmes et compositeurs attendus : tiens-le à jour ;
- cherche les appels à `hyprctl`, les chemins sous `/usr`, les noms de paquets et de matériel ;
- garde le comportement, change la façon de faire ; un programme absent doit être signalé
  à l'écran, pas faire échouer en silence ;
- ne lance ni n'installe rien : indique les paquets à la personne avec leur nom sur sa distribution ;
- dis franchement ce qui ne peut pas marcher sur son système.
