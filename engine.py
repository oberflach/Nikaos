#!/usr/bin/env python3
"""Modes for Serpantinum: an application on top of the official shell.

The official files are kept aside ("original"); original + enabled modes is
written over the installed ones. An official update installs fresh files: they
become the new original and the modes are applied again, those that no longer
fit staying off until repaired. `engine.py off` puts the official files back.
"""
import fcntl, glob, json, os, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import share, system, voice

HOME = Path.home()
ROOT = system.DATA / "nika-mode"
INSTALL = system.DATA / "serpantinum"
STATE = ROOT / "state.json"
SOCLE = "socle"
TEST = bool(os.environ.get("MODES_NO_SHELL"))  # try the files without touching a running shell


def installed():
    """(tree id, its src folder) of the official install, old or new layout."""
    current = INSTALL / "current"
    if current.is_symlink():
        tree = current.resolve()
        return tree.name, tree / "src"
    try:
        version = (INSTALL / "src/version.txt").read_text().strip()
    except OSError:
        version = "inconnue"
    return f"flat-{version}", INSTALL / "src"


TREE, LIVE = installed()


def load():
    try:
        return json.loads(STATE.read_text())
    except (OSError, ValueError):
        return {"enabled": [], "report": "", "broken": {}}


def save(state):
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=1))
    tmp.replace(STATE)


def modes():
    """Every readable mode. Folders may be written by an AI: skip bad ones."""
    found = {}
    for p in sorted((ROOT / "modes").glob("*/mode.json")):
        try:
            m = json.loads(p.read_text())
            assert m["name"] and m.setdefault("description", "") is not None
            for rel, kind in m["files"].items():
                assert kind in ("add", "modify")
                assert not rel.startswith("/") and ".." not in Path(rel).parts
                assert (p.parent / "new" / rel).is_file()
                assert kind == "add" or (p.parent / "base" / rel).is_file()
            found[p.parent.name] = m
        except (OSError, ValueError, KeyError, AssertionError, TypeError, AttributeError):
            pass
    return found


class BuildError(Exception):
    def __init__(self, mode, message):
        super().__init__(message)
        self.mode = mode


def check_file(path):
    """Cheap syntax checks, before the shell is restarted on a broken file."""
    lint = system.qmllint()
    cmd = {".qml": [lint, str(path)] if lint else None,
           ".sh": ["bash", "-n", str(path)]}.get(path.suffix)
    if path.suffix == ".py":
        compile(path.read_text(), str(path), "exec")
    elif path.suffix == ".json":
        json.loads(path.read_text())
    elif cmd and Path(shutil.which(cmd[0]) or cmd[0]).exists():
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            raise ValueError((r.stderr or r.stdout).strip()[:400])


def copy_or_link(src, dst):
    """Assets are large and never edited in place: link them."""
    if "/assets/" in src and not src.endswith(".json"):
        os.link(src, dst)
    else:
        shutil.copy2(src, dst)


def build(enabled, out, running=None):
    """Assembles original + enabled modes into `out`. Only the files that
    differ from the `running` copy are syntax checked (qmllint is slow)."""
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(ROOT / "original", out, symlinks=True, copy_function=copy_or_link,
                    ignore=shutil.ignore_patterns("__pycache__"))
    writable(out)
    known, touched = modes(), {}
    order = [m for m in enabled if m != SOCLE and m in known]
    if order and SOCLE in known:
        order.insert(0, SOCLE)
    for mid in order:
        folder, conflicts, others = ROOT / "modes" / mid, [], set()
        for rel, kind in known[mid]["files"].items():
            target, new = out / rel, folder / "new" / rel
            if kind == "add":
                if target.exists() and target.read_bytes() != new.read_bytes():
                    raise BuildError(mid, f"{rel} existe déjà avec un autre contenu")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.unlink(missing_ok=True)
                shutil.copy2(new, target)
            else:
                if not target.exists():
                    raise BuildError(mid, f"{rel} n'existe plus dans l'original")
                if rel.endswith(".json"):  # key by key: never a conflict
                    values = [json.loads(p.read_text()) for p in (folder / "base" / rel, target, new)]
                    target.unlink()
                    target.write_text(json.dumps(merge_json(*values), ensure_ascii=False, indent=2))
                    touched.setdefault(rel, []).append(mid)
                    continue
                r = subprocess.run(["git", "merge-file", "-p", str(target),
                                    str(folder / "base" / rel), str(new)], capture_output=True)
                if r.returncode >= 128 or r.returncode < 0:
                    raise BuildError(mid, f"vérification impossible de {rel} : {r.stderr.decode().strip()[:200]}")
                if r.returncode:
                    conflicts.append(rel)
                    others.update(known[m]["name"] for m in touched.get(rel, []))
                    continue
                target.unlink()
                target.write_bytes(r.stdout)
            touched.setdefault(rel, []).append(mid)
        if conflicts:
            raise BuildError(mid, "conflit dans " + ", ".join(conflicts) + (
                " avec : " + ", ".join(sorted(others)) if others else " avec la nouvelle version de l'original"))
    def invalid(rel):
        if running and (running / rel).is_file() and (running / rel).read_bytes() == (out / rel).read_bytes():
            return None
        try:
            check_file(out / rel)
        except Exception as e:
            return BuildError(touched[rel][-1], f"{rel} est invalide : {e}")

    with ThreadPoolExecutor() as pool:
        for error in pool.map(invalid, touched):
            if error:
                raise error


def writable(tree):
    """Official trees may be read-only; our copies must not be."""
    for p in [tree, *tree.rglob("*")]:
        if not p.is_symlink() and "assets" not in p.parts:
            p.chmod(p.stat().st_mode | 0o200)


def merge_json(base, ours, theirs):
    if ours == base:
        return theirs
    if theirs == base or not (isinstance(ours, dict) and isinstance(theirs, dict)):
        return ours
    base = base if isinstance(base, dict) else {}
    gone, out = object(), {}
    for key in [*ours, *(k for k in theirs if k not in ours)]:
        value = merge_json(base.get(key, gone), ours.get(key, gone), theirs.get(key, gone))
        if value is not gone:
            out[key] = value
    return out


def start_ui():
    ui = str(ROOT / "ui/shell.qml")
    if subprocess.run(["pgrep", "-f", f"quickshell -p {ui}"], capture_output=True).returncode:
        subprocess.Popen(["quickshell", "-p", ui], start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def page_workspace():
    """Workspace of the open page, or None."""
    try:
        clients = json.loads(subprocess.check_output(["hyprctl", "clients", "-j"]))
        return next((c["workspace"]["id"] for c in clients if c["title"] == "Nika Mode"), None)
    except Exception:
        return None


def open_page():
    """The bar button: closes the page if it is here, else opens it here.
    Quickshell cannot show a window again once it has been closed, so every
    opening starts a fresh application (conversations are on disk)."""
    ui = str(ROOT / "ui/shell.qml")
    voice.cancel(sys.modules[__name__])
    where = page_workspace()
    try:
        here = json.loads(subprocess.check_output(["hyprctl", "activeworkspace", "-j"]))["id"]
    except Exception:
        here = None
    subprocess.run(["pkill", "-f", f"quickshell -p {ui}"])
    if where is not None and where == here:
        return
    for _ in range(20):  # wait for the old one to be gone
        if subprocess.run(["pgrep", "-f", f"quickshell -p {ui}"], capture_output=True).returncode:
            break
        time.sleep(0.05)
    start_ui()
    for _ in range(40):
        time.sleep(0.1)
        if not subprocess.run(["quickshell", "-p", ui, "ipc", "call", "modes", "reveal", "general"],
                              capture_output=True).returncode:
            return


def locked():
    run = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp"))
    return any(run.glob("**/lock/locked")) or not subprocess.run(
        ["pgrep", "-x", "hyprlock"], capture_output=True).returncode


def shell_pid():
    r = system.run(["pgrep", "-f", "quickshell.*/quickshell/Shell.qml"], capture_output=True, text=True)
    return int(r.stdout.split()[0]) if r and r.stdout.split() else None


def shell_file():
    """The Shell.qml of the running shell, as it was started."""
    for p in Path("/proc").glob("[0-9]*/cmdline"):
        try:
            args = p.read_bytes().split(b"\0")
        except OSError:
            continue
        if args and args[0].endswith(b"quickshell"):
            found = next((a.decode() for a in args if a.endswith(b"/quickshell/Shell.qml")), None)
            if found:
                return found
    return str(LIVE / "quickshell/Shell.qml")


def restart():
    if TEST:
        return
    env = {k: v for k, v in os.environ.items() if k not in ("MAIN_QML", "SERPANTINUM_DIR")}
    subprocess.run(["serpantinum", "restart"], env=env, cwd=HOME, start_new_session=True, timeout=60,
                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def crashed(since):
    """Quickshell relaunches itself after a segfault, so look for its report."""
    reports = HOME / ".cache/quickshell/crashes"
    return reports.is_dir() and any(p.stat().st_mtime > since for p in reports.iterdir())


def bar_pid():
    """The process that currently draws the bar."""
    try:
        layers = json.loads(subprocess.check_output(["hyprctl", "layers", "-j"]))
        return next((l["pid"] for m in layers.values() for lv in m["levels"].values()
                     for l in lv if l["namespace"] == "quickshell"), None)
    except Exception:  # not Hyprland: the process itself has to do
        return shell_pid()


def healthy(timeout=20):
    """The shell is running and has drawn its bar, for a second in a row."""
    good, end = 0, time.time() + timeout
    while time.time() < end:
        time.sleep(0.25)
        good = good + 1 if bar_pid() else 0
        if good >= 4:
            return True
    return False


def loads(pid):
    """Outcome of each configuration load of that shell so far, in order."""
    log = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / f"quickshell/by-pid/{pid}/log.qslog"
    out = subprocess.run(["quickshell", "log", str(log), "--no-color"], capture_output=True, text=True).stdout
    return [ok == "Configuration Loaded" for ok in
            re.findall("Configuration Loaded|Failed to load configuration", out)]


def reloaded(pid, seen, started):
    """True once the last load is a success. The shell also reloads by itself
    while files are being written, so earlier failures do not count."""
    end, last, since = time.time() + 15, None, 0
    while time.time() < end:
        time.sleep(0.25)
        now = loads(pid)
        if crashed(started):
            return False
        if now != last:
            last, since = now, time.time()
        elif len(now) > seen:  # quiet: judge the last one
            quiet = time.time() - since
            if now[-1] and quiet > 1:
                return bar_pid() == pid
            if not now[-1] and quiet > 4:
                return False
    return False


def files_of(tree):
    return {str(p.relative_to(tree)) for p in tree.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts}


def sync(source, target):
    """Makes `target` like `source`; returns what it replaced, to undo."""
    old = {}
    new_files, old_files = files_of(source), files_of(target)
    for rel in new_files | old_files:
        src, dst = source / rel, target / rel
        if rel in new_files and rel in old_files and src.samefile(dst):
            continue
        before = dst.read_bytes() if rel in old_files else None
        after = src.read_bytes() if rel in new_files else None
        if before != after:
            old[rel] = before
            write(dst, after, src)
    return old


def write(dst, data, like=None):
    """Never in place: official files can be hard links shared between versions."""
    if dst.parent.is_dir() and not os.access(dst.parent, os.W_OK):
        dst.parent.chmod(dst.parent.stat().st_mode | 0o200)
    if data is None:
        dst.unlink(missing_ok=True)
        folder = dst.parent  # leave no empty folder behind
        while folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
            folder = folder.parent
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name("." + dst.name + ".tmp")
    tmp.write_bytes(data)
    shutil.copymode(like if like else (dst if dst.exists() else tmp), tmp)
    tmp.chmod(tmp.stat().st_mode | 0o200)
    tmp.replace(dst)


def switch(staging, running):
    """Puts the new files in the running copy and reloads the shell in place.
    A configuration that fails to load leaves the previous one on screen."""
    if TEST:
        sync(staging, running)
        return True
    pid, started = bar_pid(), time.time()
    seen = len(loads(pid)) if pid else 0
    old = sync(staging, running)
    ok = False
    if pid and not subprocess.run(["quickshell", "-p", shell_file(), "ipc", "call",
                                   "main", "forceReload"], capture_output=True).returncode:
        ok = reloaded(pid, seen, started)
    elif old:  # no shell to talk to
        restart()
        ok = healthy() and not crashed(started)
    if not ok:
        for rel, data in old.items():
            write(running / rel, data)
        restart()
        healthy()
    return ok


def apply(enabled, mode=""):
    state = load()
    if locked():
        state["report"] = "Écran verrouillé : rien n'a été changé."
        return save(state)
    running, previous = LIVE, state["enabled"]
    state.update(report="", applying=mode)
    save(state)
    known = modes()
    try:
        build(enabled, ROOT / "builds/next", running)
        if not switch(ROOT / "builds/next", running):
            added = [m for m in enabled if m not in previous]
            raise BuildError(added[-1] if added else mode, "l'interface ne se charge plus avec ce changement")
        state["enabled"] = enabled
        for m in enabled:
            state["broken"].pop(m, None)
    except BuildError as e:
        if e.mode:
            state["broken"][e.mode] = str(e)
        name = known.get(e.mode, {}).get("name", "Le changement")
        state["report"] = f"« {name} » : {e}. Rien n'a changé."
    state["applying"] = ""
    save(state)


# ---- after an update of the original -----------------------------------------

def recheck():
    """Turns off the modes that no longer fit the original, keeps the others."""
    state, known = load(), modes()
    running = LIVE
    enabled, failed = [m for m in state["enabled"] if m in known], {}
    while True:
        try:
            build(enabled, ROOT / "builds/next", running)
            break
        except BuildError as e:
            if e.mode == SOCLE:  # nothing can plug in until it is repaired
                failed[SOCLE] = str(e)
                enabled = []
                continue
            if e.mode not in enabled:
                raise
            failed[e.mode] = str(e)
            enabled.remove(e.mode)
    for mid in known:  # the modes that are off are checked too
        if mid not in enabled and mid not in failed and mid != SOCLE:
            try:
                build(enabled + [mid], ROOT / "builds/check", ROOT / "original")
            except BuildError as e:
                failed[mid] = str(e)
    if locked() or not switch(ROOT / "builds/next", running):
        state["report"] = "La vérification n'a pas pu être appliquée."
        return save(state)
    names = ", ".join(f"« {known[m]['name']} »" for m in failed)
    state.update(enabled=enabled, broken=failed, report=(
        f"Après la mise à jour, {names} n'est plus compatible et a été désactivé. Les autres modes "
        "fonctionnent." if failed else ""))
    save(state)
    if failed:
        system.run(["notify-send", "-u", "critical", "Nika Mode", state["report"]], capture_output=True)


def snapshot():
    """Keeps the official files of the installed tree aside; "original" points there."""
    kept = ROOT / "originals" / TREE
    if not kept.is_dir():
        part = kept.with_name(TREE + ".part")
        shutil.rmtree(part, ignore_errors=True)
        shutil.copytree(LIVE, part, symlinks=True, copy_function=copy_or_link,
                        ignore=shutil.ignore_patterns("__pycache__"))
        writable(part)
        part.rename(kept)
    link = ROOT / "original"
    tmp = ROOT / "original.link"
    tmp.unlink(missing_ok=True)
    tmp.symlink_to(kept)
    os.replace(tmp, link)


def follow():
    """After an official update: take the new files as the original, apply again."""
    if (INSTALL / "src").is_symlink():
        sys.exit("Les anciens modes Nikaos sont encore actifs : repasse d'abord sur Serpantinum officiel.")
    state = load()
    if (LIVE.parent / "package-managed").is_file() or str(LIVE.resolve()).startswith("/nix/"):
        sys.exit("Serpantinum est géré par le système de paquets : ses fichiers ne peuvent pas être modifiés.")
    if state.get("tree") == TREE and (ROOT / "original").is_dir():
        return
    if locked():
        return
    (ROOT / "originals").mkdir(parents=True, exist_ok=True)
    first = "tree" not in state
    snapshot()
    save(dict(state, tree=TREE))
    if not first:
        recheck()
        for old in (ROOT / "originals").iterdir():
            if old.name != TREE:
                shutil.rmtree(old, ignore_errors=True)


def status(key="general"):
    migrate_chats()
    state, out = load(), []
    for mid, m in modes().items():
        if mid == SOCLE and mid not in state["broken"]:
            continue
        changed = [r for r, k in m["files"].items() if k == "modify" and
                   (not (ROOT / "original" / r).is_file() or
                    (ROOT / "original" / r).read_bytes() != (ROOT / "modes" / mid / "base" / r).read_bytes())]
        out.append({"id": mid, "name": m["name"], "description": m["description"],
                    "on": mid in state["enabled"], "broken": state["broken"].get(mid, ""),
                    "check": bool(changed), "empty": not m["files"], "missing": system.missing(m)})
    print(json.dumps({"modes": out, "report": state["report"], "applying": state.get("applying", ""),
                      "chat": load_chat(key)["messages"][-120:], "key": key, "busy": chat_busy(), "current": current_chat(key), "history": history(key),
                      "models": models(current_ai()), "model": current_model(current_ai()),
                      "default": default_model(current_ai()),
                      "incoming": state.get("incoming"), "voice": voice.status(sys.modules[__name__]),
                      "notice": state["notice"][0] if time.time() - state.get("notice", ["", 0])[1] < 8 else "",
                      "ai": current_ai(), "available": sorted(AI), "focus": state.get("focus", [])},
                     ensure_ascii=False))


# ---- the AI inside the page -------------------------------------------------

def tool(name, pattern):
    """A command line tool, or the copy bundled with the editor extension."""
    found = shutil.which(name)
    if found:
        return found
    version = lambda h: [int(n) for n in re.findall(r"\d+", h.split("/extensions/")[1].split("/")[0])]
    hits = sorted((h for base in (".vscode", ".vscode-oss", ".cursor")
                   for h in glob.glob(str(HOME / base / "extensions" / pattern))), key=version)
    return hits[-1] if hits else None


AI = {k: v for k, v in (("claude", tool("claude", "anthropic.claude-code-*/resources/native-binary/claude")),
                        ("codex", tool("codex", "openai.chatgpt-*/bin/*/codex"))) if v}
CHATS = ROOT / "chats"


def delete_mode(mid):
    """Only a mode that is off. It goes to the trash, with its conversations."""
    state = load()
    if mid not in modes():
        return
    if mid in state["enabled"]:
        state["report"] = "Désactive ce mode avant de le supprimer."
        return save(state)
    for path in (ROOT / "modes" / mid, folder(mid)):
        if path.exists():
            if not system.run(["gio", "trash", str(path)], capture_output=True) or path.exists():
                kept = ROOT / "trash"
                kept.mkdir(exist_ok=True)
                shutil.move(str(path), str(kept / f"{path.name}-{int(time.time())}"))
    state["broken"].pop(mid, None)
    state.get("chat", {}).pop(mid, None)
    save(state)


NEW_MODE = re.compile(r"^\W*NOUVEAU_MODE\s*:\s*([^|\n]+)\|([^|\n]+)(?:\|([^\n]*))?$", re.M)


def create_draft(match, chat):
    """The entry appears at once, with the exchange that led to it."""
    base = re.sub(r"[^a-z0-9]+", "-", match[1].strip().lower()).strip("-") or "mode"
    mid, n = base, 1
    while (ROOT / "modes" / mid).exists():
        n += 1
        mid = f"{base}-{n}"
    name, description = match[2].strip(" *`"), (match[3] or "").strip(" *`")
    (ROOT / "modes" / mid).mkdir(parents=True)
    (ROOT / "modes" / mid / "mode.json").write_text(json.dumps(
        {"name": name, "description": description, "files": {}}, ensure_ascii=False, indent=1))
    said = [dict(m, text=NEW_MODE.sub("", m["text"]).strip()) for m in chat["messages"] if m["role"] in ("me", "ai")]
    said = [m for m in said if m["text"]]
    (ROOT / "modes" / mid / "MODE.md").write_text(
        f"# {name}\n\n{description}\n\n## Demande\n\n" + transcript({"messages": said}) + "\n")
    cid = new_id(mid)
    save_chat(mid, cid, {"session": {}, "context": transcript({"messages": said}), "messages": said})
    select_chat(mid, cid)
    state = load()
    state["focus"] = [mid, time.time()]
    save(state)
    return mid


def current_ai():
    ai = load().get("ai")
    return ai if ai in AI else next(iter(sorted(AI)), "")


MODELS = ROOT / "claude_models.json"


def refresh_models():
    """Asks the installed Claude Code what it offers. No request to the model."""
    ask_list = {"type": "control_request", "request_id": "1", "request": {"subtype": "initialize"}}
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "CODEX_"))}
    r = subprocess.run([AI["claude"], "-p", "--input-format", "stream-json", "--output-format", "stream-json",
                        "--verbose"], input=json.dumps(ask_list) + "\n", capture_output=True, text=True,
                       env=env, cwd=ROOT, timeout=60)
    for line in r.stdout.splitlines():
        try:
            found = json.loads(line)["response"]["response"]["models"]
        except (ValueError, KeyError, TypeError):
            continue
        out = []
        for m in found:
            first = m.get("description", "").split(" · ")
            out.append({"id": m["value"], "name": first[0] if len(first) > 1 else m.get("displayName", m["value"])})
        tmp = MODELS.with_suffix(".tmp")
        tmp.write_text(json.dumps({"cli": AI["claude"], "models": out}, ensure_ascii=False))
        return tmp.replace(MODELS)


def claude_models():
    """The kept list; asks again in the background when old or the CLI changed."""
    try:
        cache, age = json.loads(MODELS.read_text()), time.time() - MODELS.stat().st_mtime
    except (OSError, ValueError):
        cache, age = {"models": []}, None
    if age is None or age > 600 or (cache.get("cli") != AI["claude"] and age > 30):
        if age is None:
            MODELS.write_text(json.dumps(cache))
        os.utime(MODELS)  # one request at a time
        subprocess.Popen([sys.executable, str(ROOT / "engine.py"), "refresh-models"], start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return cache["models"]


def models(ai):
    """What can be picked, as each tool lists it today, with version numbers."""
    if ai == "claude":
        return [m for m in claude_models() if m["id"] != "default"]
    try:
        cache = json.loads((HOME / ".codex/models_cache.json").read_text())["models"]
        return [{"id": m["slug"], "name": m.get("display_name") or m["slug"]}
                for m in sorted(cache, key=lambda m: m.get("priority", 99)) if m.get("visibility") == "list"]
    except (OSError, ValueError, KeyError, TypeError):
        return []


def default_model(ai):
    """Name of what "default" stands for, when the tool says."""
    return next((m["name"] for m in claude_models() if m["id"] == "default"), "") if ai == "claude" else ""


def current_model(ai):
    chosen = load().get("model", {}).get(ai, "")
    offered = [m["id"] for m in models(ai)]
    # A family that disappeared from the list; full names typed by hand are kept.
    if ai == "claude" and offered and chosen.isalpha() and chosen not in offered:
        return ""
    return chosen


# ---- conversations: chats/<entry>/<id>.json, all kept until deleted

def folder(key):
    return CHATS / re.sub(r"[^\w-]", "_", key)


def chat_ids(key):
    return sorted((p.stem for p in folder(key).glob("*.json")), reverse=True)


def current_chat(key):
    cid, ids = load().get("chat", {}).get(key), chat_ids(key)
    return cid if cid in ids or (cid or "").startswith("2") else (ids[0] if ids else "")


def load_chat(key, cid=None):
    cid = current_chat(key) if cid is None else cid
    try:
        return json.loads((folder(key) / f"{cid}.json").read_text())
    except (OSError, ValueError):
        return {"session": {}, "messages": [], "context": ""}


def save_chat(key, cid, chat):
    folder(key).mkdir(parents=True, exist_ok=True)
    tmp = folder(key) / f"{cid}.tmp"
    tmp.write_text(json.dumps(chat, ensure_ascii=False))
    tmp.replace(folder(key) / f"{cid}.json")


def select_chat(key, cid):
    state = load()
    state.setdefault("chat", {})[key] = cid
    save(state)


def new_id(key):
    base = cid = time.strftime("%Y%m%d-%H%M%S")
    n = 1
    while (folder(key) / f"{cid}.json").exists():
        n += 1
        cid = f"{base}-{n}"
    return cid


def new_chat(key):
    cid = new_id(key)
    save_chat(key, cid, {"session": {}, "messages": [], "context": ""})
    select_chat(key, cid)


def delete_chat(key, cid):
    if chat_busy() == f"{key} {cid}" or cid not in chat_ids(key):
        return
    (folder(key) / f"{cid}.json").unlink()
    ids = chat_ids(key)
    select_chat(key, ids[0] if ids else "")


def history(key):
    out = []
    for cid in chat_ids(key):
        messages = load_chat(key, cid)["messages"]
        first = next((m["text"] for m in messages if m["role"] == "me"), "Conversation vide")
        when = f"{cid[6:8]}/{cid[4:6]} {cid[9:11]}:{cid[11:13]}"
        out.append({"id": cid, "title": " ".join(first.split())[:80], "when": when,
                    "count": sum(m["role"] in ("me", "ai") for m in messages)})
    return out


def migrate_chats():
    """Version 1 kept one file per entry."""
    for p in list(CHATS.glob("*.json")):
        key = p.name.split(".")[0]
        folder(key).mkdir(parents=True, exist_ok=True)
        stamp = time.strftime("%Y%m%d-%H%M%S", time.localtime(p.stat().st_mtime))
        p.rename(folder(key) / f"{stamp}.json")


def chat_busy():
    """Key of the conversation the AI is working in, or ""."""
    with open(ROOT / ".chat.lock", "a+") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return ""
        except OSError:
            f.seek(0)
            return f.read().strip() or "general"  # "<entry> <conversation>"


def transcript(chat):
    text = "\n".join(("Personne : " if m["role"] == "me" else "IA : ") + m["text"]
                     for m in chat["messages"] if m["role"] in ("me", "ai"))
    return text[-8000:]


def topic(key):
    if key not in modes():
        return ("\nConversation générale : elle sert seulement à démarrer. Tu n'y écris AUCUN fichier. Quand "
                "la demande est une nouveauté assez claire, réponds uniquement par cette ligne, sans rien "
                "d'autre : NOUVEAU_MODE: identifiant-court | Nom affiché | description en une phrase\n"
                "L'application crée alors le mode et la construction continue dans sa propre page. Si la "
                "demande est floue, pose d'abord ta question ; si c'est une simple question, réponds.")
    return (f"\nCette conversation concerne le mode « {modes()[key]['name']} » (dossier {key}). Si la "
            "demande est une nouveauté distincte, ou si on te demande un nouveau mode, crée un autre "
            "dossier au lieu d'agrandir celui-ci. L'application lui ouvrira sa propre conversation avec "
            "cet échange : écris dans son MODE.md tout ce qu'il faut pour continuer.")


def guide():
    return f"""Ce PC : {system.describe()}. Lis aussi {ROOT}/modes/AGENTS.md.
Tu es l'assistant de l'application Modes pour Serpantinum (Quickshell/QML). Réponds en
français simple à une personne qui n'est pas forcément développeuse.
Tu ajoutes ou répares des « modes » dans {ROOT}/modes, jamais ailleurs. {ROOT}/original est
l'interface d'origine : lis-la, ne la modifie jamais. Un mode est un dossier modes/<id>/ avec :
- mode.json : {{"name": "...", "description": "...", "files": {{"quickshell/x.qml": "modify", "scripts/y.py": "add"}}}}
  (chemins relatifs à original/) ;
- base/<chemin> : copie exacte du fichier d'origine pour chaque "modify" ;
- new/<chemin> : le fichier avec le mode ;
- MODE.md : ce que fait le mode, ses fichiers, ce qu'il faut vérifier.
Lis d'abord {ROOT}/modes/AI.md, puis seulement le MODE.md du mode concerné.
Change le moins possible les fichiers d'origine : mets ton code dans de nouveaux fichiers et
n'ajoute dans l'original que quelques lignes pour l'appeler. Fais de gros modes (une nouveauté
entière), pas un mode par réglage. N'active rien toi-même : la personne active le mode dans la
page, et il est vérifié à ce moment-là. Cette page a une conversation par mode."""


def claude_command(chat, key, prompt):
    session = chat["session"].get("claude")
    cmd = [AI["claude"], "-p", prompt, "--output-format", "stream-json", "--verbose",
           "--permission-mode", "acceptEdits", "--add-dir", str(ROOT / "original"),
           "--allowedTools", "Read,Glob,Grep" if key == "general" else "Read,Glob,Grep,Edit,Write",
           "--disallowedTools", f"Bash,WebFetch,WebSearch,Task,Edit(/{ROOT}/original/**)"
           + (",Edit,Write,NotebookEdit" if key == "general" else ""),
           "--append-system-prompt", guide() + topic(key)]
    return cmd + (["--resume", session] if session else [])


def codex_command(chat, key, prompt):
    cmd = [AI["codex"], "exec", "--sandbox", "read-only" if key == "general" else "workspace-write",
           "--skip-git-repo-check",
           "--json", "-C", str(ROOT / "modes")]
    session = chat["session"].get("codex")
    return cmd + (["resume", session, prompt] if session else [guide() + topic(key) + "\n\nDemande : " + prompt])


def events(ai, e):
    """(role, text) pairs to show, and the session id when the event carries it."""
    if ai == "claude":
        if e.get("type") == "assistant":
            for b in e["message"]["content"]:
                if b["type"] == "text":
                    yield "ai", b["text"]
                elif b["type"] == "tool_use":
                    target = str(b["input"].get("file_path") or b["input"].get("pattern") or "")
                    yield "step", f"{b['name']} {target.replace(str(ROOT) + '/', '')}"
        elif e.get("type") == "result" and e.get("is_error"):
            yield "error", str(e.get("result") or e.get("subtype"))
    else:
        item = e.get("item", {})
        if e.get("type") == "item.completed" and item.get("type") == "agent_message":
            yield "ai", item["text"]
        elif e.get("type") == "item.started" and item.get("command"):
            yield "step", item["command"][:120]
        elif e.get("type") in ("error", "turn.failed"):
            yield "error", str(e.get("message") or e.get("error"))


def stream(ai, command, cwd, say, session=None):
    """Runs the AI, passing on what it says and does."""
    # Not a sub-session of whatever started the shell.
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "CODEX_"))}
    with open(ROOT / "ai.log", "w") as log:
        proc = subprocess.Popen(command, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=log, text=True)
        for line in proc.stdout:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            found = e.get("session_id") or e.get("thread_id")
            if found and session:
                session(found)
            for role, text in events(ai, e):
                say(role, text)
        if proc.wait():
            say("error", (ROOT / "ai.log").read_text()[-600:] or f"{ai} s'est arrêté.")


def ask(key, prompt, shown=True):
    lock = open(ROOT / ".chat.lock", "a+")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    migrate_chats()
    cid = current_chat(key) or new_id(key)
    select_chat(key, cid)
    lock.truncate(0)
    lock.write(f"{key} {cid}")
    lock.flush()
    chat = load_chat(key, cid)
    ai = current_ai()

    def say(role, text):
        chat["messages"].append({"role": role, "text": text})
        save_chat(key, cid, chat)

    start = len(chat["messages"])
    if shown:
        say("me", prompt)
    if not ai:
        return say("error", "Aucune IA trouvée. Installe Claude Code ou Codex et connecte-toi.")
    if chat.get("context") and not chat["session"].get(ai):
        prompt = f"Contexte, repris de la conversation où ce mode a été demandé :\n{chat['context']}\n\nDemande : {prompt}"
    command = (claude_command if ai == "claude" else codex_command)(chat, key, prompt)
    if current_model(ai):
        flag = ["--model", current_model(ai)]
        command = command + flag if ai == "claude" else command[:2] + flag + command[2:]
    before = {p: p.stat().st_mtime for p in (ROOT / "modes").rglob("*") if p.is_file()}
    existing = set(modes())
    stream(ai, command, ROOT / "modes", say, lambda s: chat["session"].update({ai: s}))
    if key == "general":
        found = NEW_MODE.search("\n".join(m["text"] for m in chat["messages"][start:] if m["role"] == "ai"))
        if not found:
            return
        mid = create_draft(found, chat)
        save_chat(key, cid, {"session": {}, "context": "", "messages": []})  # ready for the next one
        lock.close()
        return ask(mid, "Construis maintenant ce mode dans son dossier, qui est déjà créé.", shown=False)
    # Check what the AI touched.
    touched = {p.relative_to(ROOT / "modes").parts[0] for p in (ROOT / "modes").rglob("*")
               if p.is_file() and p.parent != ROOT / "modes" and before.get(p) != p.stat().st_mtime}
    state, known = load(), modes()
    for mid in sorted(touched):
        if mid not in known:
            say("error", f"Le mode « {mid} » est incomplet : il n'apparaît pas dans la liste.")
            continue
        try:
            running = LIVE
            build([m for m in state["enabled"] if m != mid and m in known] + [mid], ROOT / "builds/check",
                  running)
            state["broken"].pop(mid, None)
            again = " Désactive puis réactive-le pour appliquer." if mid in state["enabled"] else ""
            if known[mid]["files"]:
                say("step", f"« {known[mid]['name']} » s'assemble : active-le pour l'essayer.{again}")
        except BuildError as e:
            say("error", f"« {known[mid]['name']} » ne s'assemble pas encore : {e}")
            if mid not in state["enabled"]:
                state["broken"][mid] = str(e)  # what the page shows is what is left
    # A new mode gets its own conversation, with what led to it.
    for mid in sorted(set(known) - existing):
        if mid == key:
            continue
        said = [m for m in chat["messages"][start:] if m["role"] in ("me", "ai")]
        first = new_id(mid)
        save_chat(mid, first, {"session": {}, "context": transcript(chat), "messages":
                  [{"role": "step", "text": "Conversation du nouveau mode, reprise de la demande :"}] + said})
        state["focus"] = [mid, time.time()]
    state = dict(load(), broken=state["broken"], focus=state.get("focus", []))
    save(state)


def adapt(mid):
    mode = modes()[mid]
    lacking = ", ".join(system.missing(mode)) or "rien de détecté"
    ask(mid, f"Adapte le mode « {mid} » (dossier {ROOT}/modes/{mid}) à ce PC. Il manque : {lacking}. Lis son "
        "MODE.md et ses fichiers, repère ce qui suppose une autre distribution, un autre compositeur, un autre "
        "matériel ou des chemins absents, et corrige-le dans new/. Dis clairement ce qui ne peut pas marcher ici "
        "et les paquets à installer, sans rien installer toi-même.")


def repair(mid):
    state = load()
    try:  # what is wrong now, not what was wrong at the update
        build([m for m in state["enabled"] if m != mid] + [mid], ROOT / "builds/check", ROOT / "original")
        state["broken"].pop(mid, None)
        state["report"] = "Ce mode est compatible : tu peux l'activer."
        return save(state)
    except BuildError as e:
        state["broken"][mid] = str(e)
        save(state)
    ask(mid, f"Répare le mode « {mid} » (dossier {ROOT}/modes/{mid}). Problème : "
        f"{load()['broken'].get(mid, 'à vérifier après une mise à jour')}. Mets base/ à jour avec "
        "original/ et reporte les changements du mode dans new/. Traite TOUS les fichiers cités.")


def off():
    """Puts the official files back."""
    if (ROOT / "original").is_dir() and load().get("tree") == TREE:
        switch(ROOT / "original", LIVE)
    state = load()
    state.update(enabled=[], report="")
    save(state)
    print("Serpantinum officiel est remis tel quel.")


def main():
    os.chdir(HOME)  # the caller's folder may be gone, and git refuses to work then
    cmd, args = (sys.argv[1] if len(sys.argv) > 1 else "status"), sys.argv[2:]
    ROOT.mkdir(parents=True, exist_ok=True)
    if cmd == "status":
        return status(*args[:1])
    if cmd == "follow":
        with open(ROOT / ".lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            return follow()
    if cmd == "ui":
        return start_ui()
    if cmd == "open":
        with open(ROOT / ".lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            follow()
        return open_page()
    if cmd == "ask":
        return ask(args[0], args[1])
    if cmd == "new-chat":
        return new_chat(args[0])
    if cmd == "select-chat":
        return select_chat(args[0], args[1])
    if cmd == "delete-chat":
        return delete_chat(args[0], args[1])
    if cmd == "delete-mode":
        return delete_mode(args[0])
    if cmd == "ai":
        return save(dict(load(), ai=args[0]))
    if cmd == "model":
        state = load()
        state.setdefault("model", {})[args[0]] = args[1]
        return save(state)
    if cmd == "refresh-models":
        return refresh_models()
    if cmd in ("copy-mode", "choose-mode", "read-mode", "add-mode", "forget-mode"):
        action = {"copy-mode": share.copy, "choose-mode": share.choose, "read-mode": share.read, "add-mode": share.add, "forget-mode": share.forget}
        return action[cmd](sys.modules[__name__], *args)
    if cmd.startswith("voice"):
        action = {"voice": voice.toggle, "voice-listen": voice.listen, "voice-send": voice.send,
                  "voice-cancel": voice.cancel, "voice-fetch": voice.fetch}
        action[cmd](sys.modules[__name__], *args)
        return
    if cmd == "adapt":
        return adapt(args[0])
    if cmd == "repair":
        return repair(args[0])
    if cmd == "check":
        enabled = sorted(set(load()["enabled"]) | {args[0]})
        build(enabled, ROOT / "builds/check")
        return print("OK")
    lock = open(ROOT / ".lock", "w")
    fcntl.flock(lock, fcntl.LOCK_EX)  # quick clicks wait their turn
    follow()
    if cmd == "off":
        off()
    elif cmd == "recheck":
        recheck()
    elif cmd in ("enable", "disable"):
        enabled = set(load()["enabled"])
        enabled = enabled | {args[0]} if cmd == "enable" else enabled - {args[0]}
        before = load()["enabled"]  # they apply first: a conflict blames the newcomer
        order = [m for m in before if m in enabled] + sorted(enabled - set(before))
        apply(order, args[0])
    else:
        sys.exit("usage: nika-mode open|follow|off|status|enable ID|disable ID")


if __name__ == "__main__":
    main()
