"""What this computer is and has, so nothing assumes the author's machine."""
import os, shutil, subprocess
from pathlib import Path

HOME = Path.home()
DATA = Path(os.environ.get("XDG_DATA_HOME") or HOME / ".local/share")
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config")


def run(cmd, **options):
    """Runs an optional tool; None when this system does not have it."""
    try:
        return subprocess.run(cmd, **options)
    except (OSError, subprocess.TimeoutExpired):
        return None


def qmllint():
    """The Qt 6 one, wherever the distribution puts it."""
    for path in ("/usr/lib/qt6/bin/qmllint", "/usr/lib64/qt6/bin/qmllint", "/usr/lib/qt6/libexec/qmllint",
                 "/usr/lib/x86_64-linux-gnu/qt6/bin/qmllint", "/usr/lib/aarch64-linux-gnu/qt6/bin/qmllint"):
        if Path(path).exists():
            return path
    return shutil.which("qmllint6") or shutil.which("qmllint-qt6") or shutil.which("qmllint")


def distribution():
    try:
        for line in Path("/etc/os-release").read_text().splitlines():
            if line.startswith("PRETTY_NAME="):
                return line.split("=", 1)[1].strip('"')
    except OSError:
        pass
    return "Linux"


def compositor():
    for name, variable in (("hyprland", "HYPRLAND_INSTANCE_SIGNATURE"), ("niri", "NIRI_SOCKET"), ("sway", "SWAYSOCK")):
        if os.environ.get(variable):
            return name
    return os.environ.get("XDG_CURRENT_DESKTOP", "").split(":")[0].lower()


def missing(mode):
    """What a mode says it needs and this computer does not have."""
    needs = mode.get("needs") or {}
    lacking = [c for c in needs.get("commands", []) if not shutil.which(c)]
    wanted, here = needs.get("compositors", []), compositor()
    if wanted and here and here not in wanted:
        lacking.append("un bureau " + " ou ".join(wanted))
    return lacking


def describe():
    manager = next((m for m in ("pacman", "dnf", "apt", "zypper", "emerge", "xbps-install", "nix") if shutil.which(m)),
                   "inconnu")
    return (f"distribution : {distribution()} ; paquets : {manager} ; compositeur : {compositor() or 'inconnu'} ; "
            f"init : {'systemd' if Path('/run/systemd/system').exists() else 'autre'}")
