# Écran tactile : clavier et gestes (compléments facultatifs)

L'installeur **ne pose pas** ces fichiers : ils demandent une compilation.
Sans eux, Nikaos garde le clavier `wvkbd` de la distribution.

## Clavier (ouverture au toucher, touche ▼)

    git clone https://git.sr.ht/~proycon/wvkbd && cd wvkbd
    git checkout v0.21.1
    git apply /chemin/vers/Nikaos/extras/touch/wvkbd-tap-only.patch
    make
    install -Dm755 wvkbd-mobintl ~/.local/share/nikaos-touch/wvkbd-mobintl

Puis activer le mode tablette (Paramètres > Général > Matériel) et recharger.
La détection des touchers demande d'être dans le groupe `input`
(`sudo usermod -aG input "$USER"`, puis se reconnecter).

## Gestes (Hyprland)

1. Compiler le plugin [hyprgrass](https://github.com/horriblename/hyprgrass)
   pour la version installée de Hyprland et placer `hyprgrass.so` dans
   `~/.local/share/nikaos-touch/`.
2. Copier `load_plugins.sh` dans `~/.config/hypr/scripts/`.
3. Ajouter le contenu de `gestures.lua` à la configuration Hyprland.

Gestes : 3 doigts à l'horizontale (espace de travail), bord bas (lanceur),
bord haut (panneau système), tape à 4 doigts (fermer la fenêtre).
