#!/usr/bin/env python3
"""
web_dashboard.py - local Door Jarvis dashboard (Python standard library only).

Run it on the Raspberry Pi or home PC:
    python3 web_dashboard.py
Then open http://<that-computer's-IP>:8765 on your phone (same home Wi-Fi).
On the same computer: http://localhost:8765

Lets you manage tasks, test the custom neural net on any sentence, simulate a
door opening by Jerimiah / Dad / Sister, and see the door trigger log.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from brain import Brain, DEFAULT_WEIGHTS  # noqa: E402
import jarvis_door as jd  # noqa: E402

BRAIN: Brain | None = None

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Door Jarvis</title>
<style>
  :root { --bg:#0b0f14; --panel:#121922; --line:#22303f; --text:#e6edf3; --muted:#8b9bab; --accent:#4cc9f0; --ok:#3ddc97; }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--bg); color:var(--text); font:16px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif; }
  main { max-width:760px; margin:0 auto; padding:20px 16px 48px; }
  h1 { font-size:22px; margin:0 0 2px; letter-spacing:.02em; }
  h2 { font-size:15px; margin:0 0 10px; color:var(--muted); text-transform:uppercase; letter-spacing:.08em; }
  .sub { color:var(--muted); margin:0 0 18px; font-size:14px; }
  section { background:var(--panel); border:1px solid var(--line); border-radius:12px; padding:14px; margin-bottom:14px; }
  input[type=text] { flex:1; min-width:0; background:#0b1118; color:var(--text); border:1px solid var(--line); border-radius:8px; padding:10px; font-size:16px; }
  button { background:#182433; color:var(--text); border:1px solid var(--line); border-radius:8px; padding:10px 12px; font-size:15px; cursor:pointer; }
  button.primary { border-color:var(--accent); color:var(--accent); }
  .row { display:flex; gap:8px; flex-wrap:wrap; }
  ul { list-style:none; padding:0; margin:10px 0 0; }
  li { display:flex; align-items:center; gap:10px; padding:8px 0; border-top:1px solid var(--line); }
  li.done span.t { text-decoration:line-through; color:var(--muted); }
  li span.t { flex:1; }
  .tag { font-size:12px; color:var(--muted); border:1px solid var(--line); border-radius:6px; padding:1px 6px; }
  .tag.high { color:#ffb454; border-color:#5a4324; }
  .out { margin-top:10px; padding:10px; background:#0b1118; border:1px solid var(--line); border-radius:8px; white-space:pre-wrap; min-height:24px; }
  .stages { display:grid; grid-template-columns:repeat(4,1fr); gap:6px; margin-top:10px; }
  .st { border:1px solid var(--line); border-radius:8px; padding:8px 6px; font-size:12px; text-align:center; color:var(--muted); }
  .st.on { border-color:var(--ok); color:var(--ok); }
  .st.off { border-color:#5a2a2a; color:#e07a7a; }
  table { width:100%; border-collapse:collapse; font-size:14px; margin-top:6px; }
  td, th { text-align:left; padding:6px 4px; border-top:1px solid var(--line); vertical-align:top; }
  th { color:var(--muted); font-weight:500; border-top:none; }
  @media (max-width:480px) { .stages { grid-template-columns:repeat(2,1fr); } }
</style>
</head>
<body>
<main>
  <h1>Door Jarvis</h1>
  <p class="sub">Local dashboard for your custom door assistant. <span id="model"></span></p>

  <section>
    <h2>Door simulator</h2>
    <div class="row">
      <button class="primary" onclick="door('jerimiah')">Jerimiah opens</button>
      <button onclick="door('dad')">Dad opens</button>
      <button onclick="door('sister')">Sister opens</button>
    </div>
    <div class="stages" id="stages">
      <div class="st">Reed Switch</div><div class="st">Face Check</div>
      <div class="st">Custom Neural Net</div><div class="st">Voice Briefing</div>
    </div>
    <div class="out" id="doorOut">Open the door to hear the briefing.</div>
  </section>

  <section>
    <h2>Tasks</h2>
    <div class="row">
      <input type="text" id="newTask" placeholder="Add a task" onkeydown="if(event.key==='Enter'){addTask()}">
      <button class="primary" onclick="addTask()">Add</button>
    </div>
    <ul id="tasks"></ul>
  </section>

  <section>
    <h2>Test the custom neural net</h2>
    <div class="row">
      <input type="text" id="cmd" placeholder="e.g. what do i have left" onkeydown="if(event.key==='Enter'){sendCmd()}">
      <button class="primary" onclick="sendCmd()">Send</button>
    </div>
    <div class="out" id="cmdOut"></div>
  </section>

  <section>
    <h2>Door trigger log</h2>
    <table><thead><tr><th>Time</th><th>Who</th><th>Result</th></tr></thead><tbody id="log"></tbody></table>
  </section>
</main>
<script>
async function api(path, body) {
  const opt = body ? {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)} : {};
  const r = await fetch(path, opt);
  return r.json();
}
function say(text) {
  if (!text || !('speechSynthesis' in window)) return;
  const u = new SpeechSynthesisUtterance(text);
  window.speechSynthesis.cancel();
  window.speechSynthesis.speak(u);
}
function esc(s) { return String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])); }

async function loadTasks() {
  const d = await api('/api/tasks');
  document.getElementById('tasks').innerHTML = d.tasks.map(t =>
    '<li class="' + (t.done ? 'done' : '') + '">' +
    '<input type="checkbox" ' + (t.done ? 'checked' : '') + ' onchange="toggle(' + t.id + ')">' +
    '<span class="t">' + esc(t.text) + '</span>' +
    '<span class="tag ' + esc(t.priority) + '">' + esc(t.priority || '') + '</span>' +
    '<button onclick="del(' + t.id + ')">Delete</button></li>').join('');
}
async function addTask() {
  const el = document.getElementById('newTask');
  const text = el.value.trim();
  if (!text) return;
  await api('/api/tasks', {action:'add', text});
  el.value = '';
  loadTasks();
}
async function toggle(id) { await api('/api/tasks', {action:'toggle', id}); loadTasks(); }
async function del(id) { await api('/api/tasks', {action:'delete', id}); loadTasks(); }

async function door(person) {
  const d = await api('/api/simulate', {person});
  const cls = {triggered:'on', verified:'on', done:'on', spoken:'on', ignored:'off', skipped:'off', silent:'off'};
  document.getElementById('stages').innerHTML = d.stages.map(s =>
    '<div class="st ' + (cls[s.status] || '') + '">' + esc(s.stage) + '<br>' + esc(s.status) + '</div>').join('');
  document.getElementById('doorOut').textContent = d.speech ? d.speech : ('Door opened by ' + d.person + '. Not you, so Jarvis stays quiet.');
  say(d.speech);
  loadLog();
}

async function sendCmd() {
  const text = document.getElementById('cmd').value.trim();
  if (!text) return;
  const d = await api('/api/command', {text});
  const scores = Object.entries(d.scores || {}).map(([k,v]) => k + ' ' + Math.round(v*100) + '%').join('  |  ');
  document.getElementById('cmdOut').textContent = 'Intent: ' + d.intent + ' (' + Math.round(d.confidence*100) + '%)\n' + d.speech + '\n' + scores;
  say(d.speech);
  loadTasks();
}

async function loadLog() {
  const d = await api('/api/log');
  document.getElementById('log').innerHTML = d.log.length ? d.log.map(e =>
    '<tr><td>' + esc((e.time || '').replace('T', ' ')) + '</td><td>' + esc(e.person) + '</td><td>' +
    esc(e.speech ? e.speech : 'ignored') + '</td></tr>').join('')
    : '<tr><td colspan="3">No door events yet.</td></tr>';
}

api('/api/model').then(d => { document.getElementById('model').textContent = d.summary; });
loadTasks(); loadLog();
</script>
</body>
</html>
"""


def model_summary() -> str:
    if BRAIN is None:
        return "No trained weights loaded."
    res = BRAIN.meta.get("results", {})
    bits = []
    for head in ("intent", "priority", "greeting"):
        if head in res:
            bits.append(f"{head} {res[head]['train_acc'] * 100:.0f}%")
    trained = BRAIN.meta.get("trained_at", "")
    return "Custom NumPy brain loaded" + (f" (train accuracy: {', '.join(bits)})" if bits else "") + \
        (f", trained {trained}" if trained else "")


class Handler(BaseHTTPRequestHandler):
    server_version = "DoorJarvis/1.0"

    def log_message(self, fmt, *args):  # quieter console
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _json(self, obj, status=200):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0:
            return {}
        try:
            return json.loads(self.rfile.read(n).decode("utf-8"))
        except json.JSONDecodeError:
            return {}

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            body = PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif path == "/api/tasks":
            self._json(jd.load_tasks())
        elif path == "/api/log":
            self._json({"log": jd.read_log(50)})
        elif path == "/api/model":
            self._json({"summary": model_summary(), "meta": BRAIN.meta if BRAIN else {}})
        else:
            self._json({"error": "not found"}, 404)

    def do_POST(self):
        path = urlparse(self.path).path
        body = self._body()
        if BRAIN is None:
            return self._json({"error": "brain not loaded"}, 500)

        if path == "/api/tasks":
            action = body.get("action")
            data = jd.load_tasks()
            if action == "add":
                text = str(body.get("text", "")).strip()
                if not text:
                    return self._json({"error": "empty task"}, 400)
                jd.add_task(text, BRAIN)
            elif action in ("toggle", "delete"):
                try:
                    tid = int(body.get("id"))
                except (TypeError, ValueError):
                    return self._json({"error": "bad id"}, 400)
                if action == "toggle":
                    for t in data["tasks"]:
                        if t.get("id") == tid:
                            t["done"] = not t.get("done")
                else:
                    data["tasks"] = [t for t in data["tasks"] if t.get("id") != tid]
                jd.save_tasks(data)
            else:
                return self._json({"error": "unknown action"}, 400)
            return self._json(jd.load_tasks())

        if path == "/api/command":
            text = str(body.get("text", "")).strip()
            if not text:
                return self._json({"error": "empty command"}, 400)
            r = jd.handle_command(BRAIN, text)
            r["scores"] = BRAIN.classify_intent(text)["scores"]
            return self._json(r)

        if path == "/api/classify":
            text = str(body.get("text", "")).strip()
            return self._json(BRAIN.classify_intent(text))

        if path == "/api/simulate":
            person = str(body.get("person", "jerimiah"))
            hour = body.get("hour")
            hour = int(hour) if isinstance(hour, (int, float)) else None
            result = jd.run_pipeline(BRAIN, jd.verify_simulated(person), speak_aloud=False,
                                     hour=hour, source="dashboard")
            return self._json(result)

        return self._json({"error": "not found"}, 404)


def main() -> int:
    global BRAIN
    ap = argparse.ArgumentParser(description="Door Jarvis local web dashboard")
    ap.add_argument("--host", default="0.0.0.0", help="0.0.0.0 lets your phone connect over Wi-Fi")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--weights", default=str(DEFAULT_WEIGHTS))
    args = ap.parse_args()
    try:
        BRAIN = Brain.load(args.weights)
    except FileNotFoundError as e:
        print(e)
        return 1
    httpd = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Door Jarvis dashboard running on port {args.port}")
    print(f"  this computer: http://localhost:{args.port}")
    print(f"  phone on Wi-Fi: http://<this computer's IP>:{args.port}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
