#!/usr/bin/env python3
"""
smoke_test.py - automated checks for Door Jarvis.

Runs in a temporary copy of tasks.json and the door log, so your real tasks
are never changed. Exit code 0 means everything passed.

    python3 smoke_test.py
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

RESULTS: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append((name, bool(ok), detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f" - {detail}" if detail else ""))


def run(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *args], cwd=cwd, capture_output=True, text=True, timeout=180)


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="door_jarvis_test_"))
    for f in ("brain.py", "train_brain.py", "train_brain_pytorch.py", "jarvis_door.py",
              "web_dashboard.py", "tasks.json"):
        shutil.copy(HERE / f, tmp / f)
    print(f"Working copy: {tmp}")

    print("\n1. Training")
    p = run(["train_brain.py", "--quiet"], tmp)
    check("train_brain.py exits cleanly", p.returncode == 0, p.stderr.strip()[-300:])
    weights = tmp / "brain_weights.npz"
    check("brain_weights.npz saved", weights.exists(),
          f"{weights.stat().st_size} bytes" if weights.exists() else "missing")

    import numpy as np
    from brain import Brain, vectorize
    brain = Brain.load(weights)
    res = brain.meta.get("results", {})
    for head in ("intent", "priority", "greeting"):
        acc = res.get(head, {}).get("train_acc", 0.0)
        check(f"{head} head train accuracy >= 95%", acc >= 0.95, f"{acc * 100:.1f}%")
    held = res.get("intent", {}).get("heldout_acc", 0.0)
    check("intent held-out paraphrase accuracy >= 85%", held >= 0.85, f"{held * 100:.1f}%")

    # Weights are real learned numbers, not zeros.
    w = np.load(weights)
    check("saved weights are non-trivial", float(np.abs(w["intent.W1"]).sum()) > 0)

    print("\n2. Inference")
    cases = {
        "what do i have left": "briefing",
        "hey jarvis what do i have left": "briefing",
        "add task buy solder": "add_task",
        "remind me to charge the camera": "add_task",
        "i finished homework": "complete_task",
        "mark the essay done": "complete_task",
        "hey jarvis": "greeting",
        "system status": "status",
        "goodbye jarvis": "stop",
    }
    wrong = [f"{c!r}->{brain.classify_intent(c)['label']}" for c, want in cases.items()
             if brain.classify_intent(c)["label"] != want]
    check(f"intent classifier on {len(cases)} commands", not wrong, ", ".join(wrong) or "all correct")
    check("unknown sentence rejected", brain.classify_intent("xylophone zebra")["label"] == "unknown")
    pr = {t: brain.classify_priority(t)["label"] for t in
          ("physics test tomorrow", "edit the video", "wash the dishes")}
    check("priority head", pr == {"physics test tomorrow": "high", "edit the video": "medium",
                                  "wash the dishes": "low"}, json.dumps(pr))
    g = brain.choose_greeting(8, 3)["label"]
    check("greeting selector (8 AM, 3 tasks)", g == "morning_busy", g)

    print("\n3. Simulated door trigger")
    p = run(["jarvis_door.py", "--simulate", "--person", "jerimiah", "--no-speak", "--hour", "8"], tmp)
    check("--simulate jerimiah exits cleanly", p.returncode == 0, p.stderr.strip()[-300:])
    check("jerimiah gets a briefing", "JARVIS:" in p.stdout and "left to do" in p.stdout,
          p.stdout.strip().replace("\n", " | ")[:200])
    p = run(["jarvis_door.py", "--simulate", "--person", "dad", "--no-speak"], tmp)
    check("--simulate dad exits cleanly", p.returncode == 0, p.stderr.strip()[-300:])
    check("dad is ignored", "staying quiet" in p.stdout and "JARVIS:" not in p.stdout,
          p.stdout.strip()[:160])
    p = run(["jarvis_door.py", "--simulate", "--person", "sister", "--no-speak"], tmp)
    check("sister is ignored", p.returncode == 0 and "staying quiet" in p.stdout)
    p = run(["jarvis_door.py", "--simulate", "--person", "jerimiah", "--no-speak",
             "--command", "add task practice scales", "--command", "what do i have left"], tmp)
    tasks = json.loads((tmp / "tasks.json").read_text())
    added = [t for t in tasks["tasks"] if t["text"] == "practice scales"]
    check("voice command adds a task", p.returncode == 0 and len(added) == 1,
          f"priority={added[0]['priority']}" if added else p.stdout[-200:])
    p = run(["jarvis_door.py", "--command", "mark practice scales done", "--no-speak"], tmp)
    tasks = json.loads((tmp / "tasks.json").read_text())
    done = [t for t in tasks["tasks"] if t["text"] == "practice scales" and t["done"]]
    check("voice command completes a task", p.returncode == 0 and len(done) == 1)
    log = [json.loads(l) for l in (tmp / "door_log.jsonl").read_text().splitlines() if l.strip()]
    check("door log records events", len(log) >= 4, f"{len(log)} events")
    p = run(["jarvis_door.py"], tmp)
    check("real-door mode without GPIO explains --simulate",
          p.returncode == 1 and "--simulate" in p.stdout, p.stdout.strip()[:120])

    print("\n4. Web dashboard")
    import web_dashboard as wd
    import jarvis_door as jd
    jd.TASKS_FILE = tmp / "tasks.json"
    jd.LOG_FILE = tmp / "door_log.jsonl"
    wd.BRAIN = brain
    server = wd.ThreadingHTTPServer(("127.0.0.1", 0), wd.Handler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"

    def get(path):
        with urllib.request.urlopen(base + path, timeout=10) as r:
            return r.status, r.read().decode("utf-8")

    def post(path, obj):
        req = urllib.request.Request(base + path, data=json.dumps(obj).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read().decode("utf-8"))

    try:
        s, html = get("/")
        check("dashboard page loads", s == 200 and "Door Jarvis" in html)
        s, body = get("/api/tasks")
        check("GET /api/tasks", s == 200 and "tasks" in json.loads(body))
        s, d = post("/api/tasks", {"action": "add", "text": "solder the reed switch"})
        new = [t for t in d["tasks"] if t["text"] == "solder the reed switch"]
        check("dashboard adds a task", s == 200 and len(new) == 1)
        s, d = post("/api/tasks", {"action": "toggle", "id": new[0]["id"]})
        check("dashboard toggles a task", [t for t in d["tasks"] if t["id"] == new[0]["id"]][0]["done"])
        s, d = post("/api/command", {"text": "what do i have left"})
        check("dashboard runs a command through the brain", d.get("intent") == "briefing",
              f"{d.get('intent')} {d.get('confidence')}")
        s, d = post("/api/simulate", {"person": "jerimiah", "hour": 19})
        check("dashboard simulates Jerimiah at the door", d.get("owner") is True and bool(d.get("speech")),
              (d.get("speech") or "")[:120])
        s, d = post("/api/simulate", {"person": "sister"})
        check("dashboard ignores sister", d.get("owner") is False and d.get("speech") is None)
        s, body = get("/api/log")
        check("dashboard serves door log", s == 200 and len(json.loads(body)["log"]) >= 6)
    finally:
        server.shutdown()
        server.server_close()

    print("\n5. PyTorch reference file")
    p = run(["train_brain_pytorch.py"], tmp)
    check("train_brain_pytorch.py runs (or explains torch is missing)", p.returncode == 0,
          p.stdout.strip().splitlines()[-1] if p.stdout.strip() else p.stderr[-200:])

    shutil.rmtree(tmp, ignore_errors=True)
    failed = [r for r in RESULTS if not r[1]]
    print(f"\n{len(RESULTS) - len(failed)}/{len(RESULTS)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
