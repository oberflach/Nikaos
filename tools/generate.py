#!/usr/bin/env python3
"""For the maintainer: refreshes modes/ and writes the "socle" mode, which holds
the few lines official Serpantinum needs so that the other modes can plug in.

usage: generate.py <official src> <prepared Nikaos original> <modes folder>
"""
import difflib, json, re, shutil, sys
from pathlib import Path

official, prepared, source = (Path(a) for a in sys.argv[1:4])
out = Path(__file__).resolve().parent.parent / "modes"
Q = "quickshell/"
GLUE = [Q + p for p in (
    "Shell.qml", "qmldir", "bar/Bar.qml", "bar/BarModuleRegistry.qml", "bar/faces/left/ActionsFace.qml",
    "guide/general/GeneralTab.qml", "guide/general/qmldir", "guide/theme/ThemeTab.qml", "guide/theme/qmldir",
    "popouts/Osd.qml", "singletons/audio/Spectrum.qml", "singletons/environment/Gamma.qml",
    "singletons/info/SysData.qml", "singletons/system/Compositor.qml", "singletons/system/CurrentFocus.qml",
    "singletons/widgetcontrols/OsdController.qml", "widgets/WidgetRegistry.qml", "wallpaper/WallpaperPicker.qml")]
GLUE.append("scripts/media_ctl.sh")
# Nikaos' own identity stays out: official name, updater and telemetry are kept.
IDENTITY = re.compile(r"Nikaos|oberflach|Updater|DailyPing|Telemetry|[Cc]hristmas|Festive|updateRequest")


def features(old, new):
    """`old` plus the changes of `new` that are not about Nikaos' identity."""
    a, b = old.split("\n"), new.split("\n")
    result = []
    for op, i, j, k, l in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        gone, come = a[i:j], b[k:l]
        if op != "equal":  # a comment naming Nikaos is dropped, it does not make its code identity
            come = [x for x in come if not (x.lstrip().startswith(("//", "#")) and IDENTITY.search(x))]
        if op == "equal":
            result += gone
        elif any(IDENTITY.search(x) for x in gone + come):
            result += gone + [x for x in come if not IDENTITY.search(x)]
        else:
            result += come
    return "\n".join(result)


def add_missing(base, extra):
    for key, value in extra.items():
        if key not in base:
            base[key] = value
        elif isinstance(value, dict) and isinstance(base[key], dict):
            add_missing(base[key], value)
    return base


shutil.rmtree(out, ignore_errors=True)
shutil.copytree(source, out)
socle, files = out / "socle", {}


def put(rel, new, base=None):
    for sub, data in (("new", new), ("base", base)):
        if data is not None:
            target = socle / sub / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    files[rel] = "add" if base is None else "modify"


for rel in GLUE:
    new, old = prepared / rel, official / rel
    if not new.is_file():
        continue
    if not old.is_file():
        put(rel, new.read_bytes())
        continue
    merged = features(old.read_text(), new.read_text())
    if merged != old.read_text():
        put(rel, merged.encode(), old.read_bytes())
# the empty stand-ins: every file a mode "modifies" that official does not have
for meta in sorted(out.glob("*/mode.json")):
    for rel, kind in json.loads(meta.read_text())["files"].items():
        if meta.parent.name != "socle" and kind == "modify" and not (official / rel).exists() and rel not in files:
            put(rel, (meta.parent / "base" / rel).read_bytes())
for path in sorted((prepared / "assets/languages").glob("*.json")):
    rel = str(path.relative_to(prepared))
    if (official / rel).is_file():
        base = json.loads((official / rel).read_text())
        new = add_missing(json.loads((official / rel).read_text()), json.loads(path.read_text()))
        if new != base:
            put(rel, json.dumps(new, ensure_ascii=False, indent=2).encode(), (official / rel).read_bytes())
(socle / "mode.json").write_text(json.dumps({
    "name": "Raccords des modes", "description": "Les lignes qui permettent aux modes de se brancher sur "
    "Serpantinum. Activé tout seul dès qu'un mode l'est.", "files": files}, ensure_ascii=False, indent=1) + "\n")
(socle / "MODE.md").write_text("# Raccords des modes\n\nCe n'est pas une nouveauté : il ajoute à Serpantinum "
    "officiel les appels vers les modes et des fichiers vides là où un mode éteint manque. Il est activé avec "
    "n'importe quel mode. Quand une version officielle change ces fichiers, c'est lui qu'on répare.\n")
# what each shipped mode expects of a computer
NEEDS = {
    "aide-raccourcis": (["hyprctl"], ["hyprland"]),
    "barre-widgets": (["playerctl", "matugen"], []),
    "fonds-ecran": (["curl", "ffmpeg", "ffprobe", "matugen", "hyprctl"], ["hyprland"]),
    "reglages": (["hyprctl"], ["hyprland"]),
    "superg": (["hyprctl", "jq", "nmcli", "powerprofilesctl"], ["hyprland"]),
    "tactile": (["hyprctl", "nmcli", "monitor-sensor", "pkexec"], ["hyprland"]),
}
for name, (commands, compositors) in NEEDS.items():
    meta = out / name / "mode.json"
    if meta.is_file():
        value = json.loads(meta.read_text())
        value["needs"] = {"commands": commands, "compositors": compositors}
        meta.write_text(json.dumps(value, ensure_ascii=False, indent=1) + "\n")
(out / "AGENTS.md").write_text((out / "AI.md").read_text() + """
## Adapter un mode à un autre Linux
Les modes ont été écrits sous Arch avec Hyprland. Ailleurs :
- pars des informations « Ce PC » données au début de la conversation ;
- `needs` dans `mode.json` liste les programmes et compositeurs attendus : tiens-le à jour ;
- cherche les appels à `hyprctl`, les chemins sous `/usr`, les noms de paquets et de matériel ;
- garde le comportement, change la façon de faire ; un programme absent doit être signalé
  à l'écran, pas faire échouer en silence ;
- ne lance ni n'installe rien : indique les paquets à la personne avec leur nom sur sa distribution ;
- dis franchement ce qui ne peut pas marcher sur son système.
""")
(out / "CLAUDE.md").write_text("@AGENTS.md\n")
print(len(files), "fichiers dans le socle")
