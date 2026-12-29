# Barre et widgets

Nuances de couleur par icône et par widget, charge du GPU, style « pills », vidéos dans les
widgets image, choix du lecteur de musique.

## Qui fait quoi
| Ajout | Fichiers |
|---|---|
| Nuances des icônes de la barre (`iconShades`) | `singletons/theme/ThemeBackend.qml`, `guide/theme/ThemeIconShadesSection.qml`, `bar/BarFaceBase.qml`, `bar/faces/bat/BatFace.qml` |
| Teinte et luminosité par widget (clic droit dans l'éditeur, `wHue`/`wLight`) | `widgets/Widget.qml`, `widgets/redactor/*`, `widgets/shaders/widget_shade.frag` |
| Charge du GPU (`SysData.gpuPercent`) | `bar/faces/sysmon/`, `quickactions/actions/SystemUsage.qml`, `widgets/faces/usage/Gpu*`, `guide/bar/modules/BarSysmonCard.qml` |
| Style de moniteur « pills » | `bar/faces/sysmon/PillsSysMonFace.qml` |
| Vidéo dans un widget image | `widgets/faces/image/ImageFaceBase.qml`, `reusables/inputs/ImagePicker.qml` (`allowVideo`) |
| Lecteur de musique choisi (`preferredName`) | `singletons/audio/MprisController.qml`, `widgets/faces/music/MusicFaceLyrics.qml` |
| Texte lisible sur un fond assombri | `reusables/display/SystemUsageCard.qml`, `widgets/faces/battery/BatteryFace.qml` |

## À préserver
- `ThemeBackend.qml` est partagé avec « Fonds d'écran » : ne touche qu'au bloc des nuances.
- Pour nuancer un nouveau module : ajouter son id dans `iconShadeIds` et `iconShadeDefaults`,
  puis utiliser `ThemeBackend.iconShade("<id>")`.
- Après avoir modifié le `.frag`, recompiler le `.qsb` :
  `/usr/lib/qt6/bin/qsb --glsl "100es,120,150" --hlsl 50 --msl 12 -o f.frag.qsb f.frag`
  (l'assistant intégré ne peut pas lancer cette commande : le dire à la personne).

## À tester
Réglage d'une nuance, clic droit sur un widget, carte GPU, widget image avec une vidéo.

## Fichiers du mode
- `quickshell/bar/BarFaceBase.qml` (modifié)
- `quickshell/bar/faces/bat/BatFace.qml` (modifié)
- `quickshell/bar/faces/sysmon/PillsSysMonFace.qml` (modifié)
- `quickshell/bar/faces/sysmon/SysMonFace.qml` (modifié)
- `quickshell/guide/bar/modules/BarSysmonCard.qml` (modifié)
- `quickshell/guide/theme/ThemeIconShadesSection.qml` (modifié)
- `quickshell/quickactions/actions/SystemUsage.qml` (modifié)
- `quickshell/reusables/canvas/RedactorImagePickerHost.qml` (modifié)
- `quickshell/reusables/display/SystemUsageCard.qml` (modifié)
- `quickshell/reusables/inputs/ImagePicker.qml` (modifié)
- `quickshell/singletons/audio/MprisController.qml` (modifié)
- `quickshell/singletons/theme/ThemeBackend.qml` (modifié)
- `quickshell/widgets/Widget.qml` (modifié)
- `quickshell/widgets/faces/battery/BatteryFace.qml` (modifié)
- `quickshell/widgets/faces/image/ImageFaceBase.qml` (modifié)
- `quickshell/widgets/faces/music/MusicFaceLyrics.qml` (modifié)
- `quickshell/widgets/faces/usage/GpuFace.qml` (ajouté)
- `quickshell/widgets/faces/usage/GpuFaceCircle.qml` (ajouté)
- `quickshell/widgets/faces/usage/UsageFaceBase.qml` (modifié)
- `quickshell/widgets/redactor/RedactorWorkspace.qml` (modifié)
- `quickshell/widgets/redactor/WidgetProxy.qml` (modifié)
- `quickshell/widgets/shaders/widget_shade.frag` (ajouté)
- `quickshell/widgets/shaders/widget_shade.frag.qsb` (ajouté)
