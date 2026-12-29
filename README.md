# Nika Mode — pour Arch Linux

Des « modes » à activer ou désactiver sur ton bureau : chacun ajoute une nouveauté, et tu peux
les couper à tout moment. Une IA (Claude Code ou Codex, avec ton compte) peut en créer, les
modifier ou les réparer.

> **Refonte totale (3.0).** Nikaos était une interface complète. Nika Mode est une application
> qui se pose sur [Serpantinum](https://github.com/ilyamiro/serpantinum). L'ancienne version est
> dans la branche [`nikaos-2`](../../tree/nikaos-2).

**Projet indépendant et non officiel.** Nika Mode n'est ni fait ni soutenu par l'équipe de
Serpantinum. Il a besoin de Serpantinum pour fonctionner. Un souci avec un mode activé se signale
ici, pas chez eux.

## Les modes fournis
| Mode | Ce qu'il apporte |
|---|---|
| `aide-raccourcis` | un écran qui rappelle les raccourcis clavier |
| `barre-widgets` | nouveaux widgets et styles de barre |
| `fonds-ecran` | recherche de fonds, vidéos, écran de verrouillage |
| `reglages` | options d'écran et de performance |
| `superg` | overlay SUPER+G : volume, notes, viseur, mode jeu |
| `tactile` | tablette, écran tactile, clavier virtuel |

## Installer
Arch Linux et dérivées (EndeavourOS, CachyOS...), avec Hyprland.

1. Installe Serpantinum : `curl -fsSL https://install.serpantinum.dev | bash`
2. Installe Nika Mode :
   ```
   curl -fsSL https://raw.githubusercontent.com/oberflach/Nikaos/master/install/get.sh | bash
   ```
3. Ouvre « Nika Mode » dans le lanceur. Tous les modes arrivent désactivés.

Pour avoir les nouveaux modes, relance la commande de l'étape 2.
Retirer : `bash ~/.local/share/nika-mode/uninstall.sh`

## Partager un mode
- **À un proche** : bouton « Copier » du mode, puis envoie le fichier. Il le glisse dans sa fenêtre.
- **Sur ce dépôt** (il faut avoir le droit d'y écrire) : depuis une copie du dépôt,
  `tools/publier.sh nom-du-mode`. Le script montre ce qui part, demande confirmation, puis publie
  une nouvelle version.

## À savoir
- L'application modifie les fichiers installés de Serpantinum et garde les originaux de côté.
- Un mode est un programme : n'ajoute que ceux de personnes de confiance.
- Aucune garantie qu'une mise à jour de Serpantinum, Quickshell ou Qt ne la gêne jamais.
- Réparer avec l'IA envoie les fichiers concernés au service de l'IA choisie.

## Licence
AGPL-3.0. Les modes reprennent et modifient des fichiers de Serpantinum, par **ilyamiro**, sous la
même licence.
