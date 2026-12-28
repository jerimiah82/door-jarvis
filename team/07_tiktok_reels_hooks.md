# Door Jarvis — 10 TikTok / Reels / Shorts Video Concepts

Each concept is built for **30–60 seconds**, vertical 9:16 framing, fast visual cuts (every 2–4 seconds), and zero dead air in the first 3 seconds.

---

## 1. The Project Hook: "I'm Building a Real-Life Jarvis for My Bedroom Door"
- **Length:** 30–40s
- **Exact Opening Hook (0–3s):**
  - *Spoken:* "I got tired of walking into my room like a normal person, so I'm building an AI that only talks to me when my door opens."
  - *On-screen text:* `Building a real-life Door JARVIS (Day 1)`
- **Visual Beats:**
  - `0:00–0:03` — Tight shot of hand swinging the bedroom door open; jump-cut to pile of parts on desk (reed switch, camera, board, jumper wires).
  - `0:03–0:10` — Overhead desk pan pointing to each part with clean 1-word labels (`Sensor`, `Camera`, `Brain`, `Voice`).
  - `0:10–0:20` — Whiteboard or tablet sketch showing the 4-step pipeline: `Door opens → Camera checks face → Neural net verifies it's me → Spoken briefing plays`.
  - `0:20–0:30` — Quick comedic beat: "And if my dad or sister walks in? Complete silence."
  - `0:30–0:38` — Taping the reed switch provisionally to the doorframe as a teaser for Part 2.
- **CTA:** "Follow to see if it actually recognizes me or locks me out of my own room."

---

## 2. Hardware Build: Wiring the Magnetic Reed Switch
- **Length:** 35–45s
- **Exact Opening Hook (0–3s):**
  - *Spoken:* "This $3 magnet is how my room knows the exact millisecond I walk in."
  - *On-screen text:* `Wiring the $3 door sensor`
- **Visual Beats:**
  - `0:00–0:03` — Extreme close-up snapping the two halves of the magnetic reed switch together with crisp audio.
  - `0:03–0:12` — Macro shot stripping wire insulation, crimping/soldering leads, and plugging into GPIO + GND on the board.
  - `0:12–0:22` — Mounting the switch cleanly on the doorframe and magnet on the door edge (alignment check).
  - `0:22–0:34` — Split-screen: top shows hand cracking the door open 1 inch; bottom shows terminal printing `DOOR_OPEN` / `DOOR_CLOSED` instantly.
  - `0:34–0:42` — Mentioning the debounce fix (showing rapid spam logs before vs. single clean trigger after).
- **CTA:** "Next up: teaching a neural net what my face looks like at 7 AM."

---

## 3. Dataset Collection: Taking 500 Weird Photos of My Own Face
- **Length:** 30–45s
- **Exact Opening Hook (0–3s):**
  - *Spoken:* "To train my Door Jarvis to recognize me, I had to film myself walking through my own door 50 times like an NPC."
  - *On-screen text:* `Step 2: Building a custom face dataset`
- **Visual Beats:**
  - `0:00–0:03` — Rapid-fire montage of Jerimiah opening the door in 5 different angles/expressions (smiling, half-asleep, looking down at phone).
  - `0:03–0:14` — Screen recording of the capture script saving cropped face bounding boxes into `/dataset/jerimiah` and `/dataset/not_jerimiah`.
  - `0:14–0:26` — Showing edge cases being captured on purpose: dim hallway lighting, backlit doorway, hoodie up, side profile.
  - `0:26–0:36` — Quick shot of collecting negative samples (empty doorway, dad/sister volunteering for 5 seconds, random angles).
  - `0:36–0:42` — Folder count hitting target number with a satisfying click sound.
- **CTA:** "Now let's see if my laptop melts training this thing."

---

## 4. Training My Own Neural Net (No Off-the-Shelf API)
- **Length:** 45–60s
- **Exact Opening Hook (0–3s):**
  - *Spoken:* "I could've used a prebuilt face API in 10 minutes, so naturally I spent 6 hours training my own neural net instead."
  - *On-screen text:* `Training my own neural net for Door JARVIS`
- **Visual Beats:**
  - `0:00–0:03` — Camera pushes into terminal running epoch 1 while laptop fans spin audibly.
  - `0:03–0:14` — Clean screen capture of data augmentation (flips, brightness shifts, slight blur) with 1-sentence plain-English explanation: "So it still knows it's me when the hallway light is off."
  - `0:14–0:28` — Time-lapse of training loss dropping and validation accuracy climbing from ~60% to 97%+.
  - `0:28–0:42` — Showing the first failure case (overfitting or misclassifying a shadowy doorway) and the quick fix (tighter confidence threshold + more negative samples).
  - `0:42–0:55` — Live webcam bounding box snapping onto Jerimiah's face with `JERIMIAH: 0.98` in green.
- **CTA:** "Next video is the real test: letting my family try to break it."

---

## 5. The Family Stress Test: Does It Actually Ignore My Dad & Sister?
- **Length:** 45–60s
- **Exact Opening Hook (0–3s):**
  - *Spoken:* "The whole point of Door Jarvis is that it ONLY talks to me—so I made my dad and sister try to trigger it."
  - *On-screen text:* `Family Stress Test: Will JARVIS ignore them?`
- **Visual Beats:**
  - `0:00–0:03` — Camera positioned inside the room facing the closed door; tension sound effect.
  - `0:03–0:15` — **Test 1 (Sister):** Door opens, reed switch triggers (`DOOR_OPEN` overlay), camera scans, terminal flashes `UNKNOWN (0.14) — SILENT`. Sister reacts to the awkward silence.
  - `0:15–0:28` — **Test 2 (Dad):** Door opens, Dad looks straight at the camera and waves. System logs `UNKNOWN (0.09) — SILENT`.
  - `0:28–0:36` — **Test 3 (Both peek in together):** Still silent (or catches a funny edge case if one happens).
  - `0:36–0:52` — **Test 4 (Jerimiah):** Door opens, `JERIMIAH (0.97)` flashes green, speaker immediately fires a crisp greeting.
- **CTA:** "Wait till you see what happens when they hold up a photo of my face."

---

## 6. Trying to Hack My Own AI (Disguises & Phone-Screen Spoof)
- **Length:** 40–50s
- **Exact Opening Hook (0–3s):**
  - *Spoken:* "Can you fool my homemade Door Jarvis with a picture of my face on a phone?"
  - *On-screen text:* `Red-teaming my own Door AI`
- **Visual Beats:**
  - `0:00–0:03` — Holding a phone showing a full-screen selfie right up to the doorway camera.
  - `0:03–0:14` — Result of the phone-screen spoof test (be 100% honest: if it fools it, show the fail and how you tighten it; if it blocks it, show the confidence score).
  - `0:14–0:26` — Rapid-fire disguise gauntlet: sunglasses, hoodie pulled tight, baseball cap, walking in while looking at phone.
  - `0:26–0:38` — On-screen scoreboard ticking `PASS / FAIL` for each round.
  - `0:38–0:46` — Quick 1-line engineering takeaway on tuning the confidence threshold between convenience and security.
- **CTA:** "Drop the hardest disguise you think would break it."

---

## 7. Engineering the Spoken Briefing (Making It Actually Useful)
- **Length:** 40–55s
- **Exact Opening Hook (0–3s):**
  - *Spoken:* "A talking door is cool for one day—unless it actually tells you something you need to know."
  - *On-screen text:* `Building the JARVIS voice briefing`
- **Visual Beats:**
  - `0:00–0:03` — Quick cut of speaker playing a dry robotic beep vs. smooth Jarvis-style voice.
  - `0:03–0:16` — Screen recording showing the 3 live data feeds being pulled in: local weather, today's calendar/deadlines, and top task/reminder.
  - `0:16–0:30` — Showing the prompt/script formatting it into a tight 10-second spoken summary (no rambling).
  - `0:30–0:42` — Adding smart cooldown logic (`Don't re-brief me if I just walked out to grab water 2 minutes ago`).
  - `0:42–0:50` — Playing a crisp 5-second audio test directly from the room speaker.
- **CTA:** "What else should Jarvis read out when I walk in?"

---

## 8. The 6-Second Lag Problem (And How I Cut It Under 1.5s)
- **Length:** 35–50s
- **Exact Opening Hook (0–3s):**
  - *Spoken:* "My Door Jarvis worked on the first try… except I was already sitting at my desk before it said hello."
  - *On-screen text:* `Fixing a 6-second AI delay`
- **Visual Beats:**
  - `0:00–0:03` — Comedic clip: Jerimiah walks in, drops backpack, sits down, scrolls phone—*then* speaker finally says "Welcome back."
  - `0:03–0:15` — On-screen latency waterfall bar showing where the 6 seconds went (`Camera warmup`, `Model load`, `API weather call`, `TTS generation`).
  - `0:15–0:32` — Three quick fixes shown as code/terminal snips: keeping the model warm in RAM, caching weather/schedule in the background every 15 minutes, and pre-caching the greeting clip.
  - `0:32–0:46` — Side-by-side stopwatch comparison: `Before: 6.2s` vs. `After: 1.3s`.
- **CTA:** "Caching > faster hardware every single time."

---

## 9. The Payoff: First Full Uncut Working Spoken Briefing
- **Length:** 45–60s
- **Exact Opening Hook (0–3s):**
  - *Spoken:* "After wiring the door, training my own neural net, and breaking it twice—here's Door Jarvis working for the first time, uncut."
  - *On-screen text:* `Door JARVIS: First Full Working Test (Uncut)`
- **Visual Beats:**
  - `0:00–0:04` — Wide shot inside the room showing the door, small mounted camera, subtle reed switch, and speaker. No cuts from here.
  - `0:04–0:10` — Door swings open; Jerimiah steps inside. Small picture-in-picture corner shows live terminal: `DOOR_OPEN → FACE MATCH (0.98) → BRIEFING`.
  - `0:10–0:32` — Room speaker delivers the real-time spoken briefing clearly (mic positioned near speaker so audio is crisp): greeting + weather + schedule/tasks.
  - `0:32–0:42` — Genuine reaction shot—no overacting, just smiling and nodding as it finishes cleanly.
  - `0:42–0:52` — Quick B-roll flash of the finished clean cable management along the doorframe.
- **CTA:** "What should I upgrade for V2—voice commands or smart lights?"

---

## 10. Full Build Breakdown: Parts, Cost & Architecture in 45 Seconds
- **Length:** 45–60s
- **Exact Opening Hook (0–3s):**
  - *Spoken:* "Here is every single part, line of logic, and dollar it took to build my Door Jarvis."
  - *On-screen text:* `Door JARVIS Full Breakdown (Save This)`
- **Visual Beats:**
  - `0:00–0:03` — Fast whip-pan from the reed switch → camera → compute board → speaker.
  - `0:03–0:18` — Rapid-fire parts & price overlay ticking up a running total in the corner (`Reed switch`, `Camera`, `Board`, `Speaker`, `Wire/tape`).
  - `0:18–0:32` — Clean 4-box software stack overlay: `GPIO Interrupt → Custom Face Net → Context Cache → TTS Voice`.
  - `0:32–0:44` — Top 3 lessons learned (1-liner each: debounce your reed switch, train on bad lighting, cache the briefing).
  - `0:44–0:52` — Final shot of door opening and Jarvis greeting him on cue.
- **CTA:** "Save this for your next weekend build—and tell me what room upgrade I should engineer next."
