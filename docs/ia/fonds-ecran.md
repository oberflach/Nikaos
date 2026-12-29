# Fonds d'écran (état de la 2.8.2)

## Fichiers
Tous sous `src/`.

| Fichier | Rôle |
|---|---|
| `quickshell/wallpaper/WallpaperPicker.qml` | sélecteur SUPER+W (styles classique, grille, galerie) |
| `quickshell/wallpaper/WallpaperEngine.qml` | lecture, transitions, diaporama, suppression des aperçus |
| `quickshell/Main.qml` | sélecteur gardé en mémoire 30 min si une recherche existe (`keepAlive`) |
| `quickshell/WindowRegistry.js` | hauteur du panneau (`h: 900`, place de la bulle) |
| `scripts/wallpaper/search_worker.py` | recherche animée multi-sites |
| `scripts/wallpaper/{motionbgs,moewalls,livesites}_search.py` | un module par site (motionbgs, moewalls, desktophut, wallpaperwaifu, livewallpapers4free) |
| `scripts/wallpaper/page_info.py` | titre, mots-clés et définition lus sur la page |
| `scripts/wallpaper/retry.py` | nouvelles tentatives réseau |
| `scripts/wallpaper/download_wallpaper.py` | téléchargement vers la bibliothèque |
| `scripts/wallpaper/search_cleanup.sh` | règle de place disque |
| `scripts/wallpaper/transcode.py` | copie allégée des vidéos à la taille de l'écran |

## Comportement à préserver (classique)
- Entrée sur un résultat : aperçu ; Entrée à nouveau : bibliothèque.
  Entrée sur un fond local : appliquer ; à nouveau : diaporama (`enterOnWallpaper`).
- Retour arrière : demande de suppression (Entrée confirme, Retour arrière annule).
- Espace maintenu : masque le sélecteur (`isPeeking`).
- Fin de liste : 3 cartes qui sautillent pendant le chargement (non
  sélectionnables), puis une carte « END ».
- La carte vidéo sélectionnée s'anime tout de suite (`wantsAutoPlay`) ; la
  bibliothèque lit la copie compilée, cadrée 16:10 comme l'image fixe
  (`mediaHeight`) ; bouton lecture en bas à droite.
- Défilement rapide (< 350 ms entre cartes) : lecture retardée de 220 ms (`rapidNav`).
- Images des cartes : `sourceSize` × `Screen.devicePixelRatio`.
- La bibliothèque est relue à chaque ouverture et une indexation n'en coupe pas
  une autre (une vidéo ajoutée a manqué dans Vidéos ; panne non reproduite, ce
  correctif vise la cause probable).

## Recherche animée
- Chaque site avance à son rythme, est abandonné après 5 lots vides ; END quand
  tous ont fini. Pages successives sans doublons (`search_offsets/`).
- Cinq cartes en forme de vague avec le compte par site ; badges MB MW DH WW L4.
- La carte lit le **petit aperçu** du site, téléchargé à l'arrivée dans
  `~/.cache/serpantinum/wallpaper/search_clips/`, supprimé en la quittant.
- Sélecteur 1080p / 1440p / 4K (« et au-dessus », tolérance 2 %, `--quality`,
  clé `quality` de `search_state.json`, défaut 2160).
- Bulle sous la carte (recherche) : titre et mots-clés ; flèche bas ouvre puis
  défile, flèche haut remonte et ferme ; un mot-clé lance une recherche.
- Ligne produite par les scripts :
  `image|video|fallback|site:id|clip|titre|mots(;)|LxH`.

## Pièges des sites (vérifiés en décembre 2026, les sites changent)
- Définition lue sur la page (`page_info.size_of`), `ffprobe` en secours.
- motionbgs : toutes les vidéos n'ont pas de 4K (`/dl/4k/` répond 500) ; ne
  l'utiliser que si la page le propose, sinon `/dl/hd/`.
- wallpaperwaifu : exige un Referer, ignore Range ; la bonne définition est la
  ligne « Resolution: » de la page, pas le menu (commun à tout le site).

## Place disque (ne pas affaiblir)
- Seule la bibliothèque est gardée. Vignettes et résultats de la **dernière**
  recherche : 30 min après l'avoir quittée (timer utilisateur
  `nikaos-search-clean`) ou jusqu'à la suivante.
- Un fond en aperçu est supprimé dès qu'un autre est affiché ; encore affiché
  après 30 min : écran noir et suppression.
- Ne **jamais** toucher `~/Images/Wallpapers`.
- Les noms d'écran se lisent dans le JSON de `hyprctl monitors -j` (un `grep`
  prenait les noms d'espaces de travail et rien n'était effacé).

## Pas fait / limites connues
- Une recherche restaurée après rechargement du shell affiche END sans continuer.
- Les aperçus des sites sont en basse définition (640 à 1280) : carte plus floue.
- Pas de recherche à partir d'une image ; mixkit non ajouté.
- Sites spécialisés anime pour la plupart.

## À tester
Pas tous essayés à la main à la sortie de la 2.8.2 : Espace, double Entrée,
suppression, flèches de la bulle, clic sur un mot-clé, sélecteur de qualité.
Vérifier aussi : résultats des 5 sites, ajout d'une vidéo puis onglet Vidéos,
effacement des aperçus.
