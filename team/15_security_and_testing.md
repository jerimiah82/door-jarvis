# Door Jarvis — Reliability, Privacy & Testing Checklist (24/7 Bedroom Deployment)

This checklist covers privacy boundaries, false-trigger prevention, 24/7 uptime hardening, and automated test cases for a bedroom Door Jarvis system.

---

## 1. Privacy & Camera Frame Security (Strict Local RAM Only)

Because this runs inside a bedroom, raw video and audio must never leave the device or persist to disk by default.

- **In-RAM Frame Processing Only**
  - Capture frames into a bounded, overwritten ring buffer in memory (`collections.deque(maxlen=2)` or fixed NumPy buffer).
  - Never write raw frames, crops, or audio clips to disk (including `/tmp`, swap, crash dumps, or debug logs).
  - Disable core dumps (`ulimit -c 0` / `LimitCORE=0` in `systemd`) and disable swap or exclude frame buffers if running on an SBC/Linux box.
  - Explicitly dereference/overwrite frame arrays immediately after inference (`frame.fill(0); del frame`).
- **Zero Cloud Leakage for Raw Media**
  - Run person/face/motion detection locally (e.g., ONNX Runtime, MediaPipe, or OpenCV) and pass only structured event metadata (e.g., `{"event": "door_opened", "person": "known_owner", "confidence": 0.91}`) to any LLM/TTS layer.
  - Block outbound network egress for the vision worker process (or bind it to `127.0.0.1` IPC only) so a bug or third-party dependency cannot upload frames.
- **Physical & Bedroom-Specific Privacy Guardrails**
  - **Door-gated camera wake:** Keep the camera stream off/idle (or masked) when the door is closed; only pull frames for a short window (e.g., 5–10 seconds) after a verified door-open event.
  - **Hardware mute / privacy mode:** Support a physical toggle switch, GPIO button, or voice/CLI "Privacy Mode" that cuts camera capture and microphone listening with a visible status LED (e.g., red = off/private, green = active).
  - **Quiet hours:** Automatically suppress spoken greetings during sleep hours (e.g., 11:00 PM – 7:00 AM) unless an explicit override is enabled.
  - **Log hygiene:** Store only timestamped state transitions (`OPEN`, `CLOSED`, `GREETED`, `SUPPRESSED_COOLDOWN`) with a 7–14 day rotating log limit (`logrotate` or `RotatingFileHandler`). Never log face embeddings, raw transcripts, or secrets.

---

## 2. Door-Sensor Debounce, Cooldown & Anti-Repeat Logic

Walking past the door, cracking it open, or rattling the latch should not cause Jarvis to greet repeatedly.

- **Hardware & Signal Debounce**
  - **Reed switch / Hall sensor:** Require a stable state change for **150–300 ms** before registering `CLOSED -> OPEN` or `OPEN -> CLOSED` (filters mechanical contact bounce and door vibrations).
  - **PIR / mmWave / ToF proximity sensor (if used):** Require sustained presence for **≥ 500 ms** and correlate with door state rather than firing on hallway shadows or pacing near the door.
- **State Machine (Edge-Triggered, Not Level-Triggered)**
  - Trigger greetings **only** on a verified `CLOSED -> OPEN` transition, never while the door simply remains open.
  - Track direction/context where possible: if the bedroom already had recent activity or an "I'm home" state is active, distinguish *entry* vs. *brief exit* (e.g., grabbing water and returning 90 seconds later).
- **Cooldown & Rate-Limiting Rules**
  - **Per-event greeting cooldown:** Enforce a configurable cooldown (default **5–10 minutes**) after any spoken greeting before another greeting can play.
  - **Re-entry grace window:** If the door opens, closes, and re-opens within **< 3 minutes**, treat it as a quick errand and suppress a full greeting (optional subtle chime or silent log only).
  - **Single-flight speech lock:** Never overlap two TTS outputs; drop or coalesce triggers arriving while Jarvis is currently speaking.
  - **Open-door timeout:** If the door is left propped open for > 15 minutes, stay in `OPEN_IDLE` without re-triggering until a full `OPEN -> CLOSED` cycle lasts at least **10 seconds**.

---

## 3. 24/7 Reliability & Recovery Checklist

- **Process Supervision (`systemd`)**
  - Run Door Jarvis as a `systemd` service with `Restart=always`, `RestartSec=3`, `StartLimitIntervalSec=60`, `StartLimitBurst=5`, and `WatchdogSec=30` (`sd_notify("WATCHDOG=1")` from the main event loop).
- **Resource & Memory Leak Guards**
  - Set `MemoryMax=512M` (or appropriate ceiling for the model) in the service unit so a leak restarts cleanly instead of OOM-freezing the host.
  - Monitor open file descriptors, camera handle leaks (`cv2.VideoCapture` release on error), and audio device locks.
- **Device Reconnect & Graceful Degradation**
  - **Camera disconnect:** Catch empty/stale frames (e.g., 5 consecutive read failures), release and re-open the capture device with exponential backoff (1s → 2s → 5s → 30s). If the camera stays down, fall back to sensor-only generic greeting ("Welcome back") rather than crashing.
  - **Audio / TTS failure:** If network TTS (or LLM greeting generator) times out (> 2.5s), fall back immediately to a local cached WAV/MP3 or offline TTS (e.g., Piper/espeak) so the greeting still feels snappy.
  - **Power / boot recovery:** Auto-start on boot, wait for audio/network targets, and read initial door sensor state on startup *without* firing a false greeting if the door happens to be open at boot.

---

## 4. Automated Test Cases

All core logic should be decoupled from physical GPIO/camera/audio hardware behind mockable interfaces (`SensorInterface`, `CameraInterface`, `SpeakerInterface`, `Clock`) so tests run fast and deterministically in CI or locally via `pytest`.

### A. Unit Tests — Debounce & Cooldown State Machine
1. **`test_reed_switch_bounce_ignored`**
   - *Input:* Rapid `CLOSED -> OPEN -> CLOSED -> OPEN` toggles within 80 ms (< 200 ms debounce window).
   - *Expected:* Zero greeting events fired; state remains `CLOSED` until stable for ≥ 200 ms.
2. **`test_valid_open_triggers_single_greeting`**
   - *Input:* Stable `CLOSED` (1s) → stable `OPEN` (300 ms).
   - *Expected:* Exactly 1 greeting triggered; state transitions to `OPEN_GREETED`.
3. **`test_propped_open_door_does_not_repeat`**
   - *Input:* Door stays `OPEN` for 30 simulated minutes with periodic motion ticks.
   - *Expected:* Exactly 1 greeting total (on initial open); zero repeats while open.
4. **`test_cooldown_suppresses_repeat_entry`**
   - *Input:* Valid open + greet at `t=0`, close at `t=10s`, re-open at `t=120s` (inside 5-minute cooldown).
   - *Expected:* Second open is logged as `SUPPRESSED_COOLDOWN`; zero second greeting.
5. **`test_greeting_rearms_after_cooldown_and_full_close`**
   - *Input:* Greet at `t=0`, close at `t=15s`, re-open at `t=360s` (> 5-minute cooldown).
   - *Expected:* Second greeting fires cleanly.
6. **`test_boot_with_door_already_open_is_silent`**
   - *Input:* Initialize state machine when initial sensor reading is `OPEN`.
   - *Expected:* State initializes to `OPEN_IDLE`; zero startup greeting.
7. **`test_quiet_hours_suppresses_audio`**
   - *Input:* Valid `CLOSED -> OPEN` at `02:15` local time (inside 23:00–07:00 quiet hours).
   - *Expected:* Event logged as `SUPPRESSED_QUIET_HOURS`; `SpeakerInterface.speak()` not called.
8. **`test_single_flight_audio_lock`**
   - *Input:* Trigger fires while `SpeakerInterface` is still playing a previous clip.
   - *Expected:* Concurrent trigger is dropped/coalesced; never two overlapping audio calls.

### B. Privacy & Security Tests
9. **`test_no_camera_frames_written_to_disk`**
   - *Input:* Run 50 simulated trigger cycles with a fake camera returning random pixel arrays; snapshot filesystem under `/workspace`, app data dir, and `/tmp` before and after.
   - *Expected:* Zero `.jpg`, `.png`, `.mp4`, `.avi`, `.npy`, or `.raw` files created anywhere on disk.
10. **`test_camera_inactive_while_door_closed`**
    - *Input:* Run event loop for 60 simulated seconds with door `CLOSED`.
    - *Expected:* `CameraInterface.read_frame()` call count is `0`.
11. **`test_privacy_mode_blocks_camera_and_mic`**
    - *Input:* Enable privacy mode, then fire a valid `CLOSED -> OPEN` event.
    - *Expected:* `CameraInterface.read_frame()` = `0`, `MicInterface.listen()` = `0`, `SpeakerInterface.speak()` = `0`.
12. **`test_logs_contain_no_sensitive_payloads`**
    - *Input:* Run full trigger pipeline with sentinel strings in mock raw frame metadata / audio buffer.
    - *Expected:* Log files contain state transitions only; zero occurrences of sentinel raw media or embedding bytes.

### C. Reliability, Fallback & Soak Tests
13. **`test_camera_disconnect_falls_back_gracefully`**
    - *Input:* `CameraInterface.read_frame()` raises `IOError` / returns `None` 5 times in a row during a door-open event.
    - *Expected:* Service does not crash; camera reconnect scheduled with backoff; generic sensor-only greeting still plays.
14. **`test_tts_timeout_uses_local_fallback`**
    - *Input:* Primary LLM/TTS provider sleeps 5s (exceeding 2.5s timeout).
    - *Expected:* Timeout cancels remote call and plays local fallback audio within 3s total latency.
15. **`test_24h_simulated_soak_memory_and_fds`**
    - *Input:* Fast-forward 24 simulated hours (e.g., 500 door open/close cycles + 10,000 idle sensor ticks) using fake clock and `tracemalloc`.
    - *Expected:* Peak RSS/traced memory stays flat after warmup (< 5% drift), open file descriptor count stays constant, and zero unhandled exceptions occur.

---

## 5. Pre-Deployment Sign-Off (Quick Run)

- [ ] `pytest -v` passes all 15 automated test cases above.
- [ ] `systemd` service restarts cleanly after `kill -9 <pid>` and recovers within 5 seconds.
- [ ] Verified `lsof -p <pid>` shows no leaked file descriptors or unexpected outbound network sockets.
- [ ] Verified physical privacy toggle / quiet hours work as expected before leaving running overnight.
