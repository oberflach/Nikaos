# Nika Mode, pour une IA qui travaille sur ce dépôt

Application qui pose des « modes » sur le Serpantinum officiel (AGPL-3.0, ilyamiro). Projet non
officiel. Les règles des modes sont dans `modes/AGENTS.md` : lis-les avant d'en toucher un.

- `engine.py` active et désactive les modes ; `ui/` la fenêtre ; `plugin/` le bouton de la barre.
- `install.sh` installe depuis ce dossier ; `install/get.sh` depuis la dernière release.
- Publier un mode : `tools/publier.sh <id>`. Une version = `version.txt`, `CHANGELOG.md`, un tag.
- Garder `LICENSE.md` et le crédit à Serpantinum. Aucune télémétrie, aucune donnée envoyée.
