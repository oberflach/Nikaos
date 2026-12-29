"""Dictation in the modes page, recognised on this computer (faster-whisper).

The words appear while speaking (a small fast model), then the accurate model
reads the whole recording once. Enter stops and sends; the stop button only
stops. The recording is deleted once read.
"""
import json, os, shutil, signal, subprocess, sys, threading, time
import system
from pathlib import Path

MODEL, LIVE_MODEL = "large-v3-turbo", "small"
RATE = 16000
LONGEST = 180  # seconds; a forgotten recording stops by itself


def paths(eng):
    home = eng.ROOT / "voice"
    return home, eng.ROOT / "voice.json", home / "recording.wav"


def load(eng):
    try:
        return json.loads(paths(eng)[1].read_text())
    except (OSError, ValueError):
        return {}


def save(eng, **value):
    file = paths(eng)[1]
    tmp = file.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False))
    tmp.replace(file)


def ready(eng):
    return (paths(eng)[0] / "ready").is_file()


def running(pid, needle):
    try:
        return needle.encode() in Path(f"/proc/{pid}/cmdline").read_bytes()
    except OSError:
        return False


def status(eng):
    state = load(eng)
    phase = state.get("phase", "")
    if phase and not running(state.get("pid"), "engine.py"):
        phase = ""
    return {"phase": phase, "ready": ready(eng), "live": state.get("live", ""), "text": state.get("text", ""),
            "stamp": state.get("stamp", 0), "send": state.get("send", ""), "key": state.get("key", ""),
            "seconds": state.get("seconds", 0), "level": state.get("level", 0)}


def whisper(eng, name=MODEL):
    from faster_whisper import WhisperModel
    return WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=max(1, (os.cpu_count() or 2) // 2),
                        download_root=str(paths(eng)[0] / "models"))


def fetch(eng):
    for name in (LIVE_MODEL, MODEL):
        whisper(eng, name)


def install(eng):
    """About 2 GB in the modes folder, no administrator rights."""
    home = paths(eng)[0]
    save(eng, phase="installing", pid=os.getpid())
    eng.share.tell(eng, "Installation de la reconnaissance vocale (environ 2 Go), quelques minutes…")
    try:
        subprocess.run([sys.executable, "-m", "venv", str(home)], check=True, capture_output=True)
        subprocess.run([str(home / "bin/pip"), "install", "-q", "faster-whisper"], check=True, capture_output=True)
        subprocess.run([str(home / "bin/python"), str(eng.ROOT / "engine.py"), "voice-fetch"], check=True,
                       capture_output=True)
        (home / "ready").touch()
        eng.share.tell(eng, "Le micro est prêt : clique dessus pour parler.")
    except (OSError, subprocess.CalledProcessError) as e:
        eng.share.tell(eng, f"Installation du vocal impossible : {e}")
    save(eng)


# The page talks to the listening process through two files: "stop" (with
# "send" beside it when Enter was pressed) and "cancel".
def flag(eng, name):
    return paths(eng)[0] / name


def start(eng, key):
    for name in ("stop", "send", "cancel"):
        flag(eng, name).unlink(missing_ok=True)
    python = str(paths(eng)[0] / "bin/python")  # the full path finds its environment
    proc = subprocess.Popen([python, str(eng.ROOT / "engine.py"), "voice-listen", key], start_new_session=True,
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    save(eng, phase="recording", pid=proc.pid, key=key)


def halt(eng, pid):
    """Stops the microphone at once, without waiting for the listener."""
    wav = str(paths(eng)[2])
    if pid and running(pid, wav):
        os.kill(pid, signal.SIGINT)


def cancel(eng):
    """The page closes: stop listening and keep nothing."""
    state = load(eng)
    if status(eng)["phase"] in ("recording", "working"):
        flag(eng, "cancel").touch()
        halt(eng, state.get("recorder"))


def toggle(eng, key="general"):
    if not ready(eng):
        if status(eng)["phase"] != "installing":
            install(eng)
        return
    phase = status(eng)["phase"]
    if phase == "recording":
        flag(eng, "stop").touch()
    elif not phase:
        start(eng, key)


def send(eng):
    """Enter: stop if still recording, and send what comes out."""
    if status(eng)["phase"] in ("recording", "working"):
        flag(eng, "send").touch()
        flag(eng, "stop").touch()


def language():
    try:
        return json.loads((system.CONFIG / "serpantinum/settings.json").read_text())["general"]["language"]
    except (OSError, ValueError, KeyError):
        return None


def recorded(wav):
    """Everything heard so far: the file is read while it is being written."""
    import numpy
    try:
        data = wav.read_bytes()
    except OSError:
        data = b""
    start = data.find(b"data", 0, 200)
    data = data[start + 8:] if start >= 0 else b""
    return numpy.frombuffer(data[:len(data) // 2 * 2], numpy.int16).astype(numpy.float32) / 32768


def words(model, audio, spoken, **options):
    # A gentle silence filter: the default one drops quiet speech.
    parts, _ = model.transcribe(audio, language=spoken, vad_filter=True, condition_on_previous_text=False,
                                vad_parameters={"threshold": 0.2, "speech_pad_ms": 600,
                                                "min_silence_duration_ms": 1500}, **options)
    return list(parts)


def joined(*texts):
    return " ".join(t.strip() for t in texts if t.strip())


def note(eng, line):
    """Figures about the last dictations, to find out why one went wrong. No audio, no words."""
    log = paths(eng)[0] / "voice.log"
    old = log.read_text().splitlines()[-40:] if log.is_file() else []
    log.write_text("\n".join(old + [time.strftime("%d/%m %H:%M:%S ") + line]) + "\n")


def heard(audio):
    """What the page shows while listening: seconds, and how loud the last one was."""
    last = audio[-RATE:]
    return {"seconds": len(audio) // RATE, "level": round(float(abs(last).max()), 3) if len(last) else 0}


def microphone(wav):
    """PipeWire, PulseAudio or plain ALSA, whichever is there."""
    for command in (["pw-record", "--rate", str(RATE), "--channels", "1", str(wav)],
                    ["parecord", f"--rate={RATE}", "--channels=1", "--format=s16le", "--file-format=wav", str(wav)],
                    ["arecord", "-q", "-f", "S16_LE", "-r", str(RATE), "-c", "1", str(wav)]):
        if shutil.which(command[0]):
            return command
    return None


def listen(eng, key):
    """Runs under the voice environment, from the first click to the text."""
    wav = paths(eng)[2]
    wav.unlink(missing_ok=True)
    mine = {"pid": os.getpid(), "key": key}
    if not microphone(wav):
        eng.share.tell(eng, "Aucun outil d'enregistrement ici (pw-record, parecord ou arecord).")
        return save(eng)
    recorder = subprocess.Popen(microphone(wav),
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    mine["recorder"] = recorder.pid
    save(eng, phase="recording", **mine)
    cancelled, stopped = flag(eng, "cancel"), flag(eng, "stop")
    accurate, result = {}, {}
    try:
        spoken = language()
        loading = threading.Thread(target=lambda: accurate.update(model=whisper(eng)), daemon=True)
        live, done, read_up_to, began = whisper(eng, LIVE_MODEL), "", 0, time.time()
        loading.start()
        while not (stopped.exists() or cancelled.exists()) and time.time() - began < LONGEST:
            everything = recorded(wav)
            audio = everything[read_up_to:]
            if recorder.poll() is not None:
                eng.share.tell(eng, "Le micro s'est arrêté tout seul : voici ce qui a été entendu.")
                note(eng, f"pw-record arrêté seul, code {recorder.returncode}")
                break
            if len(audio) < RATE:
                time.sleep(0.2)
                continue
            parts = words(live, audio, spoken, beam_size=1, temperature=0)
            # A long recording: keep the finished sentences, listen on from there.
            if len(audio) > 12 * RATE and len(parts) > 1:
                done = joined(done, *(p.text for p in parts[:-1]))
                read_up_to += int(parts[-2].end * RATE)
                parts = parts[-1:]
            save(eng, phase="recording", live=joined(done, *(p.text for p in parts)), **heard(everything), **mine)
            time.sleep(0.2)
        halt(eng, recorder.pid)
        recorder.wait(timeout=5)
        if not cancelled.exists():
            save(eng, phase="working", live=load(eng).get("live", ""), **mine)
            loading.join()
            everything = recorded(wav)
            parts = words(accurate.get("model") or live, everything, spoken)
            text = joined(*(p.text for p in parts))
            loud = [f"{abs(everything[i:i + RATE]).max():.2f}" for i in range(0, len(everything), RATE)]
            note(eng, f"{len(everything) / RATE:.1f}s enregistrées, {len(parts)} phrases, {len(text)} lettres, "
                      f"fin par {'Entrée' if flag(eng, 'send').exists() else 'bouton'}, volume/s {' '.join(loud[:60])}")
            if not text:
                eng.share.tell(eng, "Je n'ai rien entendu : vérifie que le micro n'est pas coupé.")
            if not cancelled.exists():
                result = {"text": text, "stamp": time.time(), "key": key,
                          "send": "yes" if flag(eng, "send").exists() and text else ""}
    except Exception as e:
        note(eng, f"erreur {type(e).__name__}: {e}")
        eng.share.tell(eng, f"Transcription impossible : {e}")
    finally:
        if recorder.poll() is None:
            recorder.terminate()
        wav.unlink(missing_ok=True)
        save(eng, **result)
