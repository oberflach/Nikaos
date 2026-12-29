"""Sends a mode to someone as one file, and takes one in.

What leaves is treated as if it were published: the mode's own files only (never
its conversations), no home path, and nothing that looks like a key. What comes
in is someone else's code: it is shown first and added switched off.
"""
import json, re, shutil, stat, subprocess, time, zipfile
import system
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlparse

SUFFIX = ".nika-mode.zip"
LIMIT, COUNT = 20 * 1024 * 1024, 500
SECRET = re.compile(rb"sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|AIza[A-Za-z0-9_-]{30,}|"
                    rb"-----BEGIN [A-Z ]*PRIVATE KEY")
ROOTS = ("quickshell", "scripts", "assets")


def tell(eng, text):
    eng.save(dict(eng.load(), notice=[text, time.time()]))


def downloads():
    r = system.run(["xdg-user-dir", "DOWNLOAD"], capture_output=True, text=True)
    return Path((r.stdout.strip() if r else "") or Path.home() / "Downloads")


def email():
    r = system.run(["git", "config", "--global", "user.email"], capture_output=True, text=True)
    return r.stdout.strip().encode() if r else b""


def copy(eng, mid):
    """Writes the file in Downloads and puts that file in the clipboard."""
    mode = eng.modes().get(mid)
    if not mode or not mode["files"]:
        return tell(eng, "Ce mode est encore vide : rien à copier.")
    folder = eng.ROOT / "modes" / mid
    names = ["mode.json", "MODE.md"]
    for rel, kind in mode["files"].items():
        names += [f"new/{rel}"] + ([f"base/{rel}"] if kind == "modify" else [])
    out = downloads() / "Nika Mode" / (mid + SUFFIX)
    contents, private = {}, email()
    for name in names:
        path = folder / name
        if not path.is_file():
            continue
        data = path.read_bytes().replace(str(Path.home()).encode(), b"~")
        if SECRET.search(data) or (private and private in data):
            return tell(eng, f"Copie refusée : {name} contient une clé ou ton adresse e-mail.")
        contents[name] = data
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in contents.items():
            z.writestr(name, data)
    # wl-copy stays behind to serve the clipboard: its output must not be read.
    r = system.run(["wl-copy", "--type", "text/uri-list", out.as_uri()],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    where = str(out).replace(str(Path.home()), "~")
    tell(eng, ("Copié : colle-le (Ctrl+V) dans une conversation. " if r and not r.returncode else "") + f"Fichier : {where}")


def clipboard():
    for kind in ("text/uri-list", "text/plain"):
        r = system.run(["wl-paste", "--no-newline", "--type", kind], capture_output=True, timeout=5)
        if r and not r.returncode and r.stdout.strip():
            return r.stdout.decode(errors="replace").strip().splitlines()[0]
    return ""


def local(source):
    if source.startswith("file://"):
        return Path(unquote(urlparse(source).path))
    return Path(source).expanduser()


def unpack(path):
    """(mode.json, {name: bytes}) of a mode file, or ValueError saying why not."""
    with zipfile.ZipFile(path) as z:
        items = [i for i in z.infolist() if not i.is_dir()]
        if len(items) > COUNT or sum(i.file_size for i in items) > LIMIT:
            raise ValueError("fichier trop gros")
        files = {}
        for i in items:
            parts = PurePosixPath(i.filename).parts
            inside = len(parts) > 2 and parts[0] in ("base", "new") and parts[1] in ROOTS
            if (not (inside or i.filename in ("mode.json", "MODE.md")) or ".." in parts
                    or "\\" in i.filename or stat.S_ISLNK(i.external_attr >> 16)):
                raise ValueError("il contient des fichiers qui n'ont rien à faire dans un mode")
            files[i.filename] = z.read(i)
    meta = json.loads(files["mode.json"])
    if not (isinstance(meta["name"], str) and meta["name"] and meta["files"]):
        raise ValueError("description du mode incomplète")
    for rel, kind in meta["files"].items():
        if kind not in ("add", "modify") or f"new/{rel}" not in files or (
                kind == "modify" and f"base/{rel}" not in files):
            raise ValueError("il manque des fichiers")
    return meta, files


def choose(eng):
    """The "add a mode" button: pick the file in a window."""
    start = downloads() / "Nika Mode"
    where = f"{start if start.is_dir() else downloads()}/"
    title = "Choisir un mode à ajouter"
    choosers = (["zenity", "--file-selection", f"--title={title}", f"--filename={where}"],
                ["yad", "--file", f"--title={title}", f"--filename={where}"],
                ["kdialog", "--title", title, "--getopenfilename", where])
    command = next((c for c in choosers if shutil.which(c[0])), None)
    if not command:
        return tell(eng, "Pas de fenêtre de choix de fichier ici : glisse le fichier dans la fenêtre, ou colle-le.")
    r = subprocess.run(command, capture_output=True, text=True)
    if not r.returncode and r.stdout.strip():
        read(eng, r.stdout.rstrip("\n"))


def read(eng, source=""):
    """Looks at a dropped or pasted file; the page then asks before adding it."""
    try:
        path = local(source or clipboard())
        if not path.name.endswith(".zip") or not path.is_file():
            return tell(eng, "Copie d'abord le fichier du mode (Ctrl+C dessus), ou glisse-le dans cette fenêtre.")
        meta, _ = unpack(path)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, zipfile.BadZipFile,
            subprocess.TimeoutExpired) as e:
        return tell(eng, f"Ce n'est pas un mode utilisable : {e}.")
    eng.save(dict(eng.load(), incoming={"path": str(path), "name": meta["name"],
                                        "description": str(meta.get("description", "")),
                                        "files": sorted(meta["files"])}))


def add(eng):
    state = eng.load()
    incoming = state.pop("incoming", None)
    eng.save(state)
    if not incoming:
        return
    try:
        path = Path(incoming["path"])
        meta, files = unpack(path)
        if sorted(meta["files"]) != incoming["files"]:
            raise ValueError("le fichier a changé depuis que tu l'as regardé")
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile) as e:
        return tell(eng, f"Ajout impossible : {e}.")
    base = re.sub(r"[^a-z0-9-]+", "-", path.name.split(".")[0].lower()).strip("-") or "mode"
    mid, n = base, 1
    while (eng.ROOT / "modes" / mid).exists():
        n += 1
        mid = f"{base}-{n}"
    for name, data in files.items():
        target = eng.ROOT / "modes" / mid / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    if mid not in eng.modes():
        shutil.rmtree(eng.ROOT / "modes" / mid)
        return tell(eng, "Ajout impossible : ce mode est mal formé.")
    state = eng.load()
    state["focus"] = [mid, time.time()]
    eng.save(state)
    tell(eng, f"« {meta['name']} » est ajouté, désactivé. Active-le quand tu veux.")


def forget(eng):
    state = eng.load()
    state.pop("incoming", None)
    eng.save(state)
