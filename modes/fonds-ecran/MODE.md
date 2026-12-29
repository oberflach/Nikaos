# Fonds d'écran et verrouillage

Sélecteur SUPER+W à trois styles, recherche de fonds animés sur cinq sites, diaporama,
vidéos allégées et couleurs qui suivent la transition. Désactivé : sélecteur de Serpantinum.

## Qui fait quoi
| Fichier | Rôle |
|---|---|
| `wallpaper/WallpaperPicker.qml` | le sélecteur (classique, grille, galerie) |
| `wallpaper/WallpaperEngine.qml` | lecture, transitions, diaporama, suppression des aperçus |
| `Main.qml` | sélecteur gardé en mémoire 30 min si une recherche existe (`keepAlive`) |
| `WindowRegistry.js` | hauteur du panneau (`h: 900`, place de la bulle) |
| `scripts/wallpaper/search_worker.py` | recherche animée multi-sites |
| `scripts/wallpaper/{motionbgs,moewalls,livesites}_search.py` | un module par site |
| `scripts/wallpaper/page_info.py`, `retry.py` | titre, mots-clés, définition ; nouvelles tentatives |
| `scripts/wallpaper/{download_wallpaper,transcode}.py`, `search_cleanup.sh` | téléchargement, copie allégée, place disque |
| `singletons/theme/ThemeBackend.qml` | fondu des couleurs (partagé avec « Barre et widgets ») |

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

## Écran de verrouillage

Vidéo fluide, pause quand l'écran est éteint, deux flous réglables.

### Qui fait quoi
| Fichier | Rôle |
|---|---|
| `lock/VideoLock.qml` | vidéo de fond du verrouillage |
| `lock/LockBackdrop.qml` | flous, détection de l'écran éteint |
| `guide/display/DisplayLockscreen{State,Tab}.qml` | les réglages |

### À préserver
- `VideoLock.qml` appelle `Window.window.update()` à chaque image : la vidéo est dans une
  source de flou cachée, sans cela le verrouillage tombe à 1-2 images/s.
- `LockBackdrop.qml` interroge `dpmsStatus` et met en pause les vidéos (verrou et bureau)
  quand l'écran est éteint.
- Deux curseurs : `lockscreen.wallpaperBlur` et `lockscreen.promptBlur`.

### À tester
Fluidité avec un fond animé, pause écran éteint, les deux curseurs.

## Fichiers du mode
- `quickshell/Main.qml` (modifié)
- `quickshell/WindowRegistry.js` (modifié)
- `quickshell/guide/display/DisplayLockscreenState.qml` (modifié)
- `quickshell/guide/display/DisplayLockscreenTab.qml` (modifié)
- `quickshell/guide/wallpaper/VideoWallpaperSection.qml` (ajouté)
- `quickshell/guide/wallpaper/WallpaperTab.qml` (modifié)
- `quickshell/guide/wallpaper/qmldir` (modifié)
- `quickshell/lock/LockBackdrop.qml` (modifié)
- `quickshell/lock/VideoLock.qml` (modifié)
- `quickshell/singletons/theme/Matugen.qml` (modifié)
- `quickshell/singletons/theme/ThemeBackend.qml` (modifié)
- `quickshell/singletons/theme/Wallpaper.qml` (modifié)
- `quickshell/wallpaper/WallpaperCardActions.qml` (ajouté)
- `quickshell/wallpaper/WallpaperEngine.qml` (modifié)
- `quickshell/wallpaper/WallpaperPicker.qml` (modifié)
- `quickshell/wallpaper/WallpaperStyleCard.qml` (modifié)
- `quickshell/wallpaper/qmldir` (modifié)
- `scripts/wallpaper/download_wallpaper.py` (modifié)
- `scripts/wallpaper/livesites_search.py` (ajouté)
- `scripts/wallpaper/moewalls_search.py` (ajouté)
- `scripts/wallpaper/motionbgs_search.py` (ajouté)
- `scripts/wallpaper/page_info.py` (ajouté)
- `scripts/wallpaper/retry.py` (ajouté)
- `scripts/wallpaper/search_cleanup.sh` (ajouté)
- `scripts/wallpaper/search_worker.py` (modifié)
- `scripts/wallpaper/transcode.py` (ajouté)
