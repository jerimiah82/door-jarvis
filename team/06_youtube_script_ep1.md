# Episode 1 — YouTube Script & Shot List

**Working Title:** I Built a Real Jarvis By My Bedroom Door (From Scratch, No ChatGPT)  
**Target Runtime:** ~7:00 (6:30–7:45 at a natural 155–165 WPM)  
**Spoken Word Count:** ~1,120 words  
**Tone:** Direct, dry, genuinely curious, zero cheesy YouTuber clichés (no "what's up guys," no "smash subscribe," no fake screaming). Talks to the viewer like a friend standing in his room watching him build something cool.

---

## Packaging Notes

- **Thumbnail Concept:** Split-focus shot in Jerimiah's bedroom doorway. Jerimiah half-way through the open door looking slightly amused; foreground close-up of the magnetic reed switch taped/mounted to the door frame + a small glowing status display/terminal showing `86 KB BRAIN ONLINE` and `INTENT: briefing (98.4%)`. Clean text overlay (3 words max): **`NO CHATGPT.`**
- **Retention Structure:**
  - `0:00–0:35` — Immediate proof it works + the hard constraint (no APIs, no PyTorch, 86 KB file).
  - `0:35–1:30` — The "why" (calling out fake Jarvis wrappers) + the blueprint.
  - `1:30–3:15` — Building the neural network from scratch in NumPy (visualized simply).
  - `3:15–4:30` — Mounting the door hardware + wiring the runtime.
  - `4:30–5:35` — The real failure moment (door-bounce spam + confident neural-net misfire) and the fix.
  - `5:35–6:45` — Uncut live door demo with voice commands + live dashboard.
  - `6:45–7:20` — Honest takeaway + Episode 2 hook.

---

## Full Spoken Script

### [0:00–0:35] Cold Open / Hook

**[VISUAL: Handheld shot from inside the bedroom. The door swings open. Jerimiah steps in holding a backpack. Half a second later, a speaker near the door frame speaks cleanly.]**

**JARVIS (speaker):**  
"Good evening, Jerimiah. You have three tasks left today. Priority one: finish the physics assignment."

**[CUT TO: Jerimiah at his desk, looking straight into the lens. Calm, matter-of-fact.]**

**JERIMIAH:**  
Every time someone on YouTube says "I built Jarvis," they just send a request to the ChatGPT API and put a blue circle on a screen.

I didn't want to do that. No ChatGPT. No cloud API. Not even PyTorch.

**[B-ROLL: Quick flash of `brain_weights.npz` file properties — 86 KB — next to the magnetic reed switch on the door frame.]**

The entire AI running my bedroom door right now is an 86-kilobyte file I trained from scratch in plain Python and NumPy. It triggers the second my door opens, checks the time of day, checks what I still haven't done, and actually listens when I talk back.

Here's how I built it, how it immediately broke, and what it looks like working live.

---

### [0:35–1:30] The Plan (What Door Jarvis Actually Needs to Do)

**[VISUAL: Jerimiah standing by the closed bedroom door, pointing at the top frame, then cutting to a clean 3-box diagram on screen.]**

**JERIMIAH:**  
The goal was simple. I want something mounted by my bedroom door that acts like a real room assistant—not a glorified smart speaker I forget exists.

When I walk in, three things have to happen automatically:

1. **It has to know the door opened.** That's a cheap magnetic reed switch on the frame. Magnet moves away, circuit changes, Jarvis wakes up.
2. **It has to greet me like it actually knows what's going on.** Not the same robotic "hello" at 8 AM and midnight. If it's morning and my to-do list is empty, it should sound chill. If it's late and I'm behind on four things, it should tell me.
3. **It has to understand normal spoken commands**—like *"what do I have left,"* *"add task study physics,"* or *"mark the essay done"*—without sending my voice to somebody else's server.

And the rule for Episode 1: I have to write the neural network myself so I actually understand every line of math running on my wall.

---

### [1:30–3:15] Build Beat 1 — Writing the Brain From Scratch (`brain.py`)

**[VISUAL: Screen recording of `brain.py` scrolling cleanly, then simple animated/drawn blocks showing text turning into numbers.]**

**JERIMIAH:**  
So how do you build a brain without PyTorch or an LLM?

You strip it down to what the door actually needs. I broke the brain into **three small neural networks**—three "heads"—that all live inside one weights file, `brain_weights.npz`:

- **Head 1: Intent.** Figures out what I meant when I talk. Right now it handles six intents: `briefing`, `add_task`, `complete_task`, `greeting`, `status`, and `stop`.
- **Head 2: Greeting.** Takes the hour of the day and how many tasks I have open, and picks the right vibe—like `morning_clear`, `morning_busy`, `evening`, or `all_done`.
- **Head 3: Priority.** Looks at a new task and predicts whether it's high, medium, or low urgency.

**[VISUAL: Close-up of the forward-pass lines in `brain.py`: `h = np.maximum(X @ self.W1 + self.b1, 0.0)` and `probs = softmax(...)`.]**

Under the hood, each head is a two-layer multilayer perceptron written in raw NumPy.

First, `tokenize()` cleans up whatever I say and expands contractions—so *"what's left"* and *"what is left"* look identical. Then `vectorize()` turns the sentence into a bag-of-words count vector—basically a row of numbers.

Those numbers multiply through a hidden layer with a ReLU activation, then through an output layer with softmax, which spits out a probability for every possible command.

**[VISUAL: Terminal running `python3 train_brain.py` — loss dropping rapidly, held-out test accuracy printing.]**

And for training, there's no fake "if-else" shortcuts. It runs real backpropagation—computing the gradient of the cross-entropy loss, pushing it backward through softmax, the output weights, ReLU, and the input weights, and nudging every number with gradient descent.

I wrote a set of training phrases, plus a held-out test set of paraphrases the network never sees during training—stuff like *"new task buy a reed switch"* and *"mark the essay done."*

I ran `train_brain.py`. It finished in seconds, dumped all three trained networks into one 86-kilobyte file, and actually generalized to phrases I never trained it on.

---

### [3:15–4:30] Build Beat 2 — Wiring the Door & Runtime

**[VISUAL: Overhead/desk shot of parts: magnetic reed switch, wires, mic, small speaker, computer/board. Quick montage of mounting the switch to the door frame and testing the open/close signal.]**

**JERIMIAH:**  
A neural net sitting in a terminal isn't Jarvis. It needs to live on the door.

I mounted the magnetic reed switch right on the upper door frame—magnet on the door, switch on the jamb. Close the door, magnet holds the switch shut. Crack the door open, the state flips immediately.

**[VISUAL: Screen cut showing `jarvis_door.py` event logs + `web_dashboard.py` open in a browser showing task list and live intent predictions.]**

Then I tied the whole loop together in `jarvis_door.py`:
- Door opens → triggers the `greeting` head using the current clock and my open task count.
- Speaker reads the greeting and gives a quick briefing if I have stuff due.
- Microphone listens for a command → passes the transcript straight into the `intent` head → updates my task list and the local `web_dashboard.py` page in real time.

On paper, clean. In real life, it lasted about twelve seconds before doing something deeply annoying.

---

### [4:30–5:35] The Funny Failure Moment

**[VISUAL: Real test footage by the door. Jerimiah cracks the door slightly to grab something, pauses, opens it wider. The speaker fires over itself multiple times.]**

**JARVIS (overlapping/glitchy):**  
"Good evening, Jeri—Good evening, Jerimiah. You have—"

**JERIMIAH (deadpan, staring at the camera):**  
Yeah. So two things went wrong immediately.

First: **switch bounce.** When you open a bedroom door normally—or hesitate for half a second—the reed switch doesn't always flip cleanly once. Sometimes it flickers open-closed-open in milliseconds. So Jarvis greeted me three times in one second like a haunted hotel lobby.

**[VISUAL: Quick cut to terminal log showing a misclassified sentence or accidental trigger when someone else opens the door.]**

Second: the neural net was *way* too confident on words it didn't know. I walked in, muttered something completely unrelated, and because the word *"done"* was in the sentence, Jarvis cheerfully marked my actual homework complete. Which—honestly, tempting—but definitely a bug.

**[VISUAL: Code diff / terminal showing debounce timer, cooldown window, and confidence threshold + extra training examples.]**

The fix took ten minutes:
1. Added a proper **debounce and cooldown timer** on the door sensor—if the door just triggered, it chills out instead of spamming me every time I walk out to get water.
2. Added a **confidence threshold** on the softmax output. If the brain isn't sure what I meant, it doesn't guess and randomly delete my to-do list.
3. Expanded the training phrases in `train_brain.py` and retrained the 86 KB weights file.

After that, it was time for an actual uncut test.

---

### [5:35–6:45] The Live Door Demo

**[VISUAL: Single continuous wide shot from inside the bedroom, showing both the door and a secondary angle/PiP of the live `web_dashboard.py` screen.]**

**JERIMIAH:**  
No cuts, no faked audio. Let's walk out, close the door, and come back in.

**[ACTION: Jerimiah steps out, shuts the door completely, waits a couple seconds, then opens the door and walks in.]**

**JARVIS (speaker):**  
"Good evening, Jerimiah. You have two tasks left on your list."

**JERIMIAH (speaking naturally toward the door mic):**  
"Jarvis, what do I have left?"

**[PiP: Terminal/dashboard highlights `intent: briefing` with confidence score.]**

**JARVIS (speaker):**  
"Your open tasks are: study physics, and edit the video."

**JERIMIAH:**  
"Add task film the outro."

**[PiP: `intent: add_task` + `priority` head assigns priority; task pops onto `web_dashboard.py`.]**

**JARVIS (speaker):**  
"Added: film the outro."

**JERIMIAH:**  
"Mark edit the video done."

**[PiP: `intent: complete_task`; task checks off on the dashboard.]**

**JARVIS (speaker):**  
"Checked off: edit the video."

**JERIMIAH:**  
"System status."

**JARVIS (speaker):**  
"All systems online. Local brain loaded."

**JERIMIAH (turning to camera, small genuine smile):**  
Zero internet calls. Zero OpenAI bill. Just matrix multiplication running by my door.

---

### [6:45–7:20] Outro & Episode 2 Setup

**[VISUAL: Jerimiah back at his desk, holding up the reed switch or gesturing toward the door behind him.]**

**JERIMIAH:**  
Is it perfect? Not even close.

Right now, if my dad or my sister opens my door, Jarvis still thinks it's me and reads them my to-do list. The bag-of-words brain also doesn't understand word order yet—if I phrase something weird, it can still trip up. And physically, the setup on the door frame still looks like a prototype.

In Episode 2, I'm fixing the enclosure, adding proper wake-word detection, and figuring out how to make it know *who* actually walked in.

If you want to see the code or follow the build, I'll drop the details below. See you in the next one.

**[END CARD: Clean minimal fade to Episode 2 placeholder / channel link. No loud outro music.]**

---

## Complete Shot List & B-Roll Plan

| Shot # | Timestamp | Framing / Camera | Visual / Action | Audio / SFX | Edit / Retention Note |
|---|---|---|---|---|---|
| 1 | 0:00–0:10 | Handheld medium-wide, inside bedroom facing door | Door swings open; Jerimiah walks in with backpack. Speaker fires greeting right on cue. | Room audio + clean Jarvis speaker capture (record speaker cleanly or mic it close) | Start on movement within frame 1. Zero intro logo. |
| 2 | 0:10–0:22 | Locked-off medium shot at desk (eye level) | Jerimiah delivers the "no ChatGPT / no PyTorch" hook directly to camera. | Clean desk mic (dry, close) | Tight jump cuts—trim every dead pause. |
| 3 | 0:22–0:35 | Macro B-roll + screen insert | Quick cuts: `brain_weights.npz` (86 KB) file info → reed switch on door frame → terminal inference line. | Subtle low-key synth pulse under VO | Visual proof of the 86 KB constraint. |
| 4 | 0:35–1:00 | Medium shot standing beside closed door | Jerimiah points to top of door frame explaining the three requirements. | Desk/lav mic | Match hand gesture to 3-step graphic overlay. |
| 5 | 1:00–1:30 | Clean motion graphic / whiteboard-style overlay | Simple 3-node flow: `Door Switch` → `3-Head NumPy Brain` → `Voice + Dashboard`. | VO continues smoothly | Keep graphic clean, dark background, monospace font. |
| 6 | 1:30–2:05 | Screen recording (`brain.py`) | Scroll past docstring; highlight `HEADS = ("intent", "greeting", "priority")`. | VO + light key-click SFX | Zoom in 150% so code is readable on phones. |
| 7 | 2:05–2:45 | Animated code/math callout | Highlight `tokenize()` → `vectorize()` → `ReLU` → `softmax` → backprop. Show sentence `"what's left"` turning into `[0, 1, 0, 1...]`. | VO | Never hold static code >5 seconds; animate each step. |
| 8 | 2:45–3:15 | Screen recording (Terminal) | Run `python3 train_brain.py`. Show loss dropping and held-out test accuracy passing. | Real terminal run sped up 1.25x if needed | Emphasize speed + 86 KB output file size. |
| 9 | 3:15–3:50 | Overhead desk shot + tight door-frame B-roll | Lay out reed switch, wire, mic, speaker. Fast montage mounting magnet + switch to door jamb. | Crisp physical foley (tape/screw/door click) | 1.5–3 sec clips; keep build energy moving. |
| 10 | 3:50–4:30 | Split screen: door opening + `web_dashboard.py` | Show switch state flipping in terminal and dashboard syncing. | VO | Transition right into "lasted 12 seconds." |
| 11 | 4:30–4:55 | Handheld / tripod by door (real fail) | Jerimiah cracks door slightly; Jarvis double/triple-fires greeting over itself. Quick pan to Jerimiah's deadpan face. | Unedited room audio (funny overlap) | Don't over-edit the comedy—let the awkward 1-second silence land. |
| 12 | 4:55–5:15 | Screen recording (Terminal bug) | Show accidental `complete_task` misfire log when casual sentence contains `"done"`. | VO | Highlight the wrong prediction in red. |
| 13 | 5:15–5:35 | Quick code diff B-roll | Show debounce/cooldown, confidence threshold check, and retraining `brain_weights.npz`. | VO + short confirmation chime | Fast 20-second payoff—don't bog down in debugging syntax. |
| 14 | 5:35–6:45 | Wide locked-off room shot + PiP screen recording | Uncut live demo: exit room, close door, re-enter, run all 4 voice commands (`briefing`, `add_task`, `complete_task`, `status`) while dashboard updates live in corner PiP. | Live room audio (keep completely uncut to prove it's real) | Add subtle `"UNCUT LIVE DEMO"` badge in top corner. |
| 15 | 6:45–7:20 | Medium shot at desk (door visible in background) | Honest breakdown of current flaws (dad/sister triggering it, bag-of-words word order, raw enclosure) + Episode 2 tease. | Clean mic, gentle fade out | End cleanly on the last word—no lingering 20-second outro. |

---

## Quick Solo-Filming Checklist (Bedroom Setup)

- **Audio first:** Put a lapel/desk mic close enough to catch both Jerimiah's voice and the Jarvis speaker clearly during the live demo, or record the speaker line-out / TTS log separately only as a backup (keep the room sound real so viewers trust the demo).
- **Readable code on mobile:** Bump editor/terminal font size to **18–20pt** before recording `brain.py`, `train_brain.py`, and `web_dashboard.py`.
- **Lighting:** Open blinds or bounce one desk lamp off the wall toward the doorway so the door frame and reed switch aren't in shadow during Shot 1 and Shot 14.
- **Pacing rule:** During the build sections (`1:30–4:30`), never leave a single talking-head or static code frame on screen for more than **5–7 seconds** without a zoom, highlight, or B-roll cut.
