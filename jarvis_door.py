#!/usr/bin/env python3
"""
jarvis_door.py - Door Jarvis runtime for a Raspberry Pi or home PC.

Pipeline each time the bedroom door opens:
  1. Reed switch   - a magnetic reed switch on the door frame closes/opens a GPIO pin
  2. Face check    - who opened it? Only Jerimiah gets a briefing
  3. Custom brain  - loads brain_weights.npz (trained by train_brain.py) to pick the
                     greeting style and rank tasks, and to understand voice commands
  4. Voice briefing- speaks the tasks still left, using local text-to-speech

Test it on any computer without hardware:
    python3 jarvis_door.py --simulate --person jerimiah
    python3 jarvis_door.py --simulate --person dad
    python3 jarvis_door.py --simulate --person jerimiah --command "what do i have left"

Real door on a Raspberry Pi (reed switch between GPIO17 and GND):
    python3 jarvis_door.py --verify face
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from brain import GREETING_TEMPLATES, Brain, DEFAULT_WEIGHTS  # noqa: E402

TASKS_FILE = HERE / "tasks.json"
LOG_FILE = HERE / "door_log.jsonl"
FACES_DIR = HERE / "faces"          # faces/jerimiah/*.jpg, faces/dad/*.jpg, ...
OWNER_DEFAULT = "Jerimiah"

STAGES = ("Reed Switch", "Face Check", "Custom Neural Net", "Voice Briefing")


# ---------------------------------------------------------------------------
# Tasks (tasks.json)
# ---------------------------------------------------------------------------

def load_tasks(path: Path | None = None) -> dict:
    path = TASKS_FILE if path is None else path
    if not path.exists():
        return {"owner": OWNER_DEFAULT, "tasks": []}
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    data.setdefault("owner", OWNER_DEFAULT)
    data.setdefault("tasks", [])
    return data


def save_tasks(data: dict, path: Path | None = None) -> None:
    path = TASKS_FILE if path is None else path
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    tmp.replace(path)


def open_tasks(data: dict) -> list[dict]:
    return [t for t in data["tasks"] if not t.get("done")]


def add_task(text: str, brain: Brain | None = None, path: Path | None = None) -> dict:
    data = load_tasks(path)
    text = text.strip()
    priority = brain.classify_priority(text)["label"] if brain else "medium"
    new_id = max([t.get("id", 0) for t in data["tasks"]], default=0) + 1
    task = {"id": new_id, "text": text, "done": False, "priority": priority}
    data["tasks"].append(task)
    save_tasks(data, path)
    return task


def complete_task(query: str, path: Path | None = None) -> dict | None:
    """Mark the open task whose words best match the query as done."""
    data = load_tasks(path)
    q = set(re.findall(r"[a-z0-9]+", query.lower()))
    filler = {"i", "finished", "done", "mark", "it", "as", "complete", "completed",
              "check", "off", "the", "my", "with", "is", "task", "cross", "did", "a"}
    q -= filler
    best, best_score = None, 0
    candidates = open_tasks(data)
    for t in candidates:
        words = set(re.findall(r"[a-z0-9]+", t["text"].lower()))
        score = len(q & words)
        if score > best_score:
            best, best_score = t, score
    if best is None and len(candidates) == 1 and not q:
        best = candidates[0]  # "mark it done" with only one task left
    if best is None:
        return None
    best["done"] = True
    save_tasks(data, path)
    return best


# ---------------------------------------------------------------------------
# Door log
# ---------------------------------------------------------------------------

def log_event(event: dict, path: Path | None = None) -> None:
    path = LOG_FILE if path is None else path
    event = {"time": datetime.now().isoformat(timespec="seconds"), **event}
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(event) + "\n")


def read_log(limit: int = 50, path: Path | None = None) -> list[dict]:
    path = LOG_FILE if path is None else path
    if not path.exists():
        return []
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    return rows[-limit:][::-1]


# ---------------------------------------------------------------------------
# Stage 1: reed switch
# ---------------------------------------------------------------------------

class ReedSwitch:
    """Magnetic reed switch on a GPIO pin. Falls back with a clear message."""

    def __init__(self, pin: int = 17):
        self.pin = pin
        try:
            from gpiozero import Button  # type: ignore
        except Exception as e:  # not a Pi, or gpiozero missing
            raise RuntimeError(
                "GPIO is not available on this computer. Use --simulate to test, "
                "or run on the Raspberry Pi with: pip install gpiozero"
            ) from e
        # Reed switches are normally wired so the pin reads LOW when the magnet
        # is near (door closed). pull_up=True + the magnet leaving = door opened.
        self.button = Button(pin, pull_up=True)

    def wait_for_open(self) -> None:
        # Wait until the door is closed first, then until it opens, so one
        # opening is one event.
        while not self.button.is_pressed:
            time.sleep(0.05)
        while self.button.is_pressed:
            time.sleep(0.05)


# ---------------------------------------------------------------------------
# Stage 2: person verification
# ---------------------------------------------------------------------------

def verify_simulated(person: str) -> dict:
    person = (person or "unknown").strip().lower()
    return {"person": person, "method": "simulated", "confidence": 1.0}


def verify_face(camera_index: int = 0, threshold: float = 70.0) -> dict:
    """
    Local face recognition with OpenCV's LBPH recognizer, trained on the photos
    in faces/<name>/*.jpg. Returns the closest name, or "unknown".
    Needs: pip install opencv-contrib-python
    """
    try:
        import cv2  # type: ignore
        import numpy as np
    except ImportError:
        return {"person": "unknown", "method": "face", "error": "opencv not installed"}
    if not hasattr(cv2, "face"):
        return {"person": "unknown", "method": "face",
                "error": "install opencv-contrib-python for the LBPH face recognizer"}

    cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

    def crop_face(img):
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
        faces = cascade.detectMultiScale(gray, 1.2, 5)
        if len(faces) == 0:
            return None
        x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
        return cv2.resize(gray[y:y + h, x:x + w], (160, 160))

    samples, ids, names = [], [], []
    if FACES_DIR.exists():
        for person_dir in sorted(p for p in FACES_DIR.iterdir() if p.is_dir()):
            names.append(person_dir.name.lower())
            for img_path in sorted(person_dir.glob("*")):
                img = cv2.imread(str(img_path))
                if img is None:
                    continue
                face = crop_face(img)
                if face is not None:
                    samples.append(face)
                    ids.append(len(names) - 1)
    if not samples:
        return {"person": "unknown", "method": "face",
                "error": f"no training photos found in {FACES_DIR}/<name>/"}

    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.train(samples, np.array(ids))

    cam = cv2.VideoCapture(camera_index)
    face = None
    for _ in range(30):  # give the camera a moment to find a face
        ok, frame = cam.read()
        if ok:
            face = crop_face(frame)
            if face is not None:
                break
        time.sleep(0.1)
    cam.release()
    if face is None:
        return {"person": "unknown", "method": "face", "error": "no face seen"}
    label, distance = recognizer.predict(face)
    # LBPH distance: lower = closer match.
    if distance > threshold:
        return {"person": "unknown", "method": "face", "distance": float(distance)}
    return {"person": names[label], "method": "face", "distance": float(distance),
            "confidence": max(0.0, 1.0 - float(distance) / 100.0)}


def verify_ble(owner_mac: str, scan_seconds: int = 6) -> dict:
    """
    Phone proximity check: is Jerimiah's phone nearby over Bluetooth?
    Uses bluetoothctl (built into Raspberry Pi OS). owner_mac like AA:BB:CC:DD:EE:FF.
    """
    if not owner_mac:
        return {"person": "unknown", "method": "ble", "error": "no --owner-mac given"}
    if not shutil.which("bluetoothctl"):
        return {"person": "unknown", "method": "ble", "error": "bluetoothctl not found"}
    try:
        subprocess.run(["bluetoothctl", "--timeout", str(scan_seconds), "scan", "on"],
                       capture_output=True, timeout=scan_seconds + 5)
        out = subprocess.run(["bluetoothctl", "devices"], capture_output=True,
                             text=True, timeout=5).stdout
    except Exception as e:
        return {"person": "unknown", "method": "ble", "error": str(e)}
    nearby = owner_mac.lower() in out.lower()
    return {"person": "jerimiah" if nearby else "unknown", "method": "ble"}


# ---------------------------------------------------------------------------
# Stage 3: custom neural net -> briefing
# ---------------------------------------------------------------------------

PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def build_briefing(brain: Brain, data: dict, hour: int | None = None) -> dict:
    hour = datetime.now().hour if hour is None else hour
    owner = data.get("owner", OWNER_DEFAULT)
    todo = sorted(open_tasks(data), key=lambda t: PRIORITY_ORDER.get(t.get("priority", "medium"), 1))
    greet = brain.choose_greeting(hour, len(todo))
    greeting = GREETING_TEMPLATES.get(greet["label"], "Hey {name}.").format(name=owner)

    if not todo:
        if greet["label"] not in ("all_done", "morning_clear"):
            greeting += " Nothing left on your list."
        speech = greeting
    else:
        n = len(todo)
        speech = f"{greeting} You have {n} thing{'s' if n != 1 else ''} left to do: "
        parts = []
        for t in todo:
            pr = t.get("priority", "medium")
            parts.append(f"{t['text']}" + (" (high priority)" if pr == "high" else ""))
        if len(parts) == 1:
            speech += parts[0] + "."
        else:
            speech += ", ".join(parts[:-1]) + ", and " + parts[-1] + "."
    return {"speech": speech, "greeting_style": greet["label"],
            "greeting_confidence": round(greet["confidence"], 3),
            "open_tasks": [t["text"] for t in todo]}


# Pull the task text out of a command like "add task buy solder" or "remind me to ..."
_ADD_PREFIX = re.compile(
    r"^(?:hey |ok |please )*(?:jarvis[, ]+)?(?:please )?"
    r"(?:add(?: a)?(?: task)?|new task|remind me to|remember to|put)\s+", re.I)


def extract_added_task(command: str) -> str:
    text = _ADD_PREFIX.sub("", command.strip(), count=1)
    text = re.sub(r"\s+(?:on|to) my list\s*$", "", text, flags=re.I)
    text = re.sub(r"\s+please\s*$", "", text, flags=re.I)
    return text.strip(" .")


def handle_command(brain: Brain, command: str, hour: int | None = None) -> dict:
    """Classify a voice/typed command with the custom net and act on it."""
    intent = brain.classify_intent(command)
    label = intent["label"]
    data = load_tasks()
    result = {"command": command, "intent": label, "confidence": round(intent["confidence"], 3)}

    if label == "briefing":
        result["speech"] = build_briefing(brain, data, hour)["speech"]
    elif label == "greeting":
        g = brain.choose_greeting(datetime.now().hour if hour is None else hour,
                                  len(open_tasks(data)))
        result["speech"] = GREETING_TEMPLATES.get(g["label"], "Hey {name}.").format(
            name=data.get("owner", OWNER_DEFAULT)) + " What can I do for you?"
    elif label == "add_task":
        text = extract_added_task(command)
        if not text or text.lower() in {"task", "a task"}:
            result["speech"] = "What should I add?"
        else:
            task = add_task(text, brain)
            result["task"] = task
            result["speech"] = f"Added {task['text']} as {task['priority']} priority."
    elif label == "complete_task":
        task = complete_task(command)
        if task:
            left = len(open_tasks(load_tasks()))
            result["task"] = task
            result["speech"] = f"Nice. Marked {task['text']} done. {left} left."
        else:
            result["speech"] = "I couldn't tell which task you meant."
    elif label == "status":
        left = len(open_tasks(data))
        result["speech"] = f"All systems online. {left} task{'s' if left != 1 else ''} open."
    elif label == "stop":
        result["speech"] = "Okay. I'll be here when you get back."
    else:
        result["speech"] = "Sorry, I didn't understand that. Try: what do I have left?"
    return result


# ---------------------------------------------------------------------------
# Stage 4: local text-to-speech
# ---------------------------------------------------------------------------

def speak(text: str, enabled: bool = True) -> str:
    """Speak with the first local TTS engine found. Always prints the line."""
    print(f"JARVIS: {text}")
    if not enabled:
        return "printed"
    engines = [
        ("piper", None),
        ("espeak-ng", ["espeak-ng", "-s", "160", text]),
        ("espeak", ["espeak", "-s", "160", text]),
        ("say", ["say", text]),
        ("spd-say", ["spd-say", "-w", text]),
    ]
    for name, cmd in engines:
        if not shutil.which(name):
            continue
        try:
            if name == "piper":
                voice = HERE / "voice.onnx"
                if not voice.exists():
                    continue
                wav = HERE / "speech.wav"
                subprocess.run(["piper", "--model", str(voice), "--output_file", str(wav)],
                               input=text, text=True, capture_output=True, timeout=30)
                player = shutil.which("aplay")
                if player:
                    subprocess.run([player, str(wav)], capture_output=True, timeout=60)
                return "piper"
            subprocess.run(cmd, capture_output=True, timeout=60)
            return name
        except Exception:
            continue
    return "printed"  # no TTS engine installed; the printed line is the output


# ---------------------------------------------------------------------------
# Full door pipeline
# ---------------------------------------------------------------------------

def run_pipeline(brain: Brain, identity: dict, owner: str = "jerimiah",
                 speak_aloud: bool = True, hour: int | None = None,
                 source: str = "door") -> dict:
    stages = [{"stage": STAGES[0], "status": "triggered"}]
    person = identity.get("person", "unknown")
    is_owner = person == owner.lower()
    stages.append({"stage": STAGES[1], "status": "verified" if is_owner else "ignored",
                   "person": person, "method": identity.get("method")})

    event = {"source": source, "person": person, "method": identity.get("method"),
             "owner": is_owner}
    if not is_owner:
        stages.append({"stage": STAGES[2], "status": "skipped"})
        stages.append({"stage": STAGES[3], "status": "silent"})
        print(f"Door opened by {person}. Not {owner.title()} - staying quiet.")
        event["speech"] = None
        log_event(event)
        return {"stages": stages, "speech": None, "person": person, "owner": False}

    briefing = build_briefing(brain, load_tasks(), hour)
    stages.append({"stage": STAGES[2], "status": "done",
                   "greeting_style": briefing["greeting_style"],
                   "confidence": briefing["greeting_confidence"]})
    engine = speak(briefing["speech"], enabled=speak_aloud)
    stages.append({"stage": STAGES[3], "status": "spoken", "engine": engine})
    event["speech"] = briefing["speech"]
    log_event(event)
    return {"stages": stages, "speech": briefing["speech"], "person": person,
            "owner": True, "briefing": briefing}


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(description="Door Jarvis runtime")
    ap.add_argument("--simulate", action="store_true",
                    help="pretend the door opened (no GPIO needed)")
    ap.add_argument("--person", default="jerimiah",
                    help="who opens the door in --simulate mode: jerimiah, dad, sister")
    ap.add_argument("--command", action="append", default=[],
                    help="run a voice command through the custom brain (repeatable)")
    ap.add_argument("--interactive", action="store_true",
                    help="after the briefing, type commands to talk to Jarvis")
    ap.add_argument("--verify", choices=["face", "ble", "assume-owner"], default="assume-owner",
                    help="how to identify who opened the real door")
    ap.add_argument("--owner", default="jerimiah", help="name that gets the briefing")
    ap.add_argument("--owner-mac", default="", help="Bluetooth MAC of your phone (for --verify ble)")
    ap.add_argument("--pin", type=int, default=17, help="GPIO pin for the reed switch")
    ap.add_argument("--hour", type=int, default=None, help="override hour (0-23) for testing")
    ap.add_argument("--no-speak", action="store_true", help="print only, no audio")
    ap.add_argument("--list", action="store_true", help="print tasks and exit")
    ap.add_argument("--add", metavar="TEXT", help="add a task and exit")
    ap.add_argument("--done", metavar="TEXT", help="mark a matching task done and exit")
    ap.add_argument("--weights", default=str(DEFAULT_WEIGHTS))
    args = ap.parse_args()

    try:
        brain = Brain.load(args.weights)
    except FileNotFoundError as e:
        print(e)
        return 1

    if args.list:
        for t in load_tasks()["tasks"]:
            print(f"[{'x' if t.get('done') else ' '}] {t['id']:>2}  {t['text']}  ({t.get('priority')})")
        return 0
    if args.add:
        t = add_task(args.add, brain)
        print(f"Added: {t['text']} ({t['priority']})")
        return 0
    if args.done:
        t = complete_task(args.done)
        print(f"Done: {t['text']}" if t else "No matching open task.")
        return 0

    speak_aloud = not args.no_speak

    if args.command and not args.simulate:
        for c in args.command:
            r = handle_command(brain, c, args.hour)
            print(f"intent: {r['intent']} ({r['confidence']:.2f})")
            speak(r["speech"], enabled=speak_aloud)
        return 0

    if args.simulate:
        print(f"[simulate] Door opened by: {args.person}")
        run_pipeline(brain, verify_simulated(args.person), args.owner, speak_aloud,
                     args.hour, source="simulate")
        for c in args.command:
            r = handle_command(brain, c, args.hour)
            print(f"intent: {r['intent']} ({r['confidence']:.2f})")
            speak(r["speech"], enabled=speak_aloud)
    else:
        try:
            reed = ReedSwitch(args.pin)
        except RuntimeError as e:
            print(e)
            return 1
        print(f"Door Jarvis watching GPIO{args.pin}. Ctrl+C to stop.")
        try:
            while True:
                reed.wait_for_open()
                if args.verify == "face":
                    identity = verify_face()
                elif args.verify == "ble":
                    identity = verify_ble(args.owner_mac)
                else:
                    identity = {"person": args.owner, "method": "assume-owner"}
                run_pipeline(brain, identity, args.owner, speak_aloud, args.hour)
                time.sleep(2)  # debounce
        except KeyboardInterrupt:
            print("\nStopped.")
            return 0

    if args.interactive:
        print("Type a command (or 'quit'):")
        while True:
            try:
                c = input("> ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if not c or c.lower() in {"quit", "exit"}:
                break
            r = handle_command(brain, c, args.hour)
            print(f"intent: {r['intent']} ({r['confidence']:.2f})")
            speak(r["speech"], enabled=speak_aloud)
    return 0


if __name__ == "__main__":
    sys.exit(main())
