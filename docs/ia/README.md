# Notes pour les IA : ajouts Nikaos à préserver

Lis **uniquement** la fiche qui correspond à la tâche :

| La tâche concerne | Fiche |
|---|---|
| les fonds d'écran (sélecteur, recherche, fonds animés, diaporama, place disque) | [fonds-ecran.md](fonds-ecran.md) |
| l'écran de verrouillage, les flous, l'overlay SUPER+G | [verrouillage-et-flou.md](verrouillage-et-flou.md) |
| le clavier tactile, le mode tablette, les gestes | [tactile.md](tactile.md) |
| **fusionner une nouvelle version de Serpantinum** | les trois, et la procédure ci-dessous |

## Fusionner une nouvelle version de Serpantinum

Des mises à jour ont déjà effacé des ajouts sans que personne sache lesquels.

1. Avant la fusion, lis les trois fiches et note le commit de départ.
2. Fusionne. En cas de conflit, garde le **comportement** décrit dans les
   fiches, même si le code d'origine a changé de place.
3. Après la fusion, compare avec la dernière version connue comme bonne (le tag
   Nikaos qui précède la fusion, par exemple `v2.8.2`) :
   `git diff v2.8.2 -- src/` puis, fichier par fichier, vérifie que chaque
   ligne disparue est voulue. `git show v2.8.2:chemin/du/fichier` redonne
   l'original ; `git diff v2.8.1 v2.8.2 -- chemin` montre ce que 2.8.2 avait
   ajouté.
4. Vérifie chaque point « À tester » des fiches. Ne déclare pas réussi ce que
   tu n'as pas essayé.
5. Mets les fiches à jour (et leur liste de fichiers) avec la version publiée.
