# Door Jarvis

A bedroom-door assistant you build and train yourself. When the door opens, a magnetic reed switch wakes it up, a person check decides whether it is you, your own neural network (trained from scratch, no outside AI) picks the greeting, and it speaks the tasks you still have left. Your dad or sister opening the door gets silence.

## Files

| File | What it does |
| --- | --- |
| `brain.py` | The neural network itself: bag-of-words input, ReLU hidden layer, softmax output, forward pass and backpropagation, all in NumPy. Loads and saves `brain_weights.npz`. |
| `train_brain.py` | Trains three heads and saves `brain_weights.npz`: **intent** (what a command means), **greeting** (greeting style from time of day and workload), **priority** (high / medium / low for a task). |
| `train_brain_pytorch.py` | The same network in PyTorch, for reference once you install PyTorch (`pip install torch`). The runtime uses the NumPy weights. |
| `brain_weights.npz` | The trained weights. This file is your trained AI. |
| `jarvis_door.py` | Runtime for the Pi or PC: reed switch, person check, brain, `tasks.json`, local text-to-speech, door log. |
| `web_dashboard.py` | Local web dashboard (standard library only) to manage tasks, test the brain, simulate the door, and see the log from your phone. |
| `tasks.json` | Your task list. |
| `door_log.jsonl` | Created on the first door event. One JSON line per opening. |
| `smoke_test.py` | Automated checks for training, inference, the simulated door, and the dashboard. Uses a temporary copy, so your tasks stay untouched. |

## Quick start (any computer)

```bash
cd door_jarvis
python3 train_brain.py
python3 jarvis_door.py --simulate --person jerimiah
python3 jarvis_door.py --simulate --person dad
python3 jarvis_door.py --simulate --person jerimiah --command "add task edit the video" --command "what do i have left"
python3 jarvis_door.py --simulate --person jerimiah --interactive
python3 smoke_test.py
```

Needs Python 3.9+ and NumPy (`pip install numpy`).

Task shortcuts:

```bash
python3 jarvis_door.py --list
python3 jarvis_door.py --add "study for chemistry quiz"
python3 jarvis_door.py --done "chemistry quiz"
```

## Dashboard on your phone

```bash
python3 web_dashboard.py
```

Open `http://localhost:8765` on the same computer, or `http://<computer-IP>:8765` on your phone over the same home Wi-Fi. Find the IP with `hostname -I`.

## Raspberry Pi setup

1. Install Raspberry Pi OS, then:
   ```bash
   sudo apt update
   sudo apt install -y python3-numpy python3-gpiozero espeak-ng
   ```
2. Wire the reed switch: one lead to **GPIO17** (physical pin 11), the other to **GND** (physical pin 9). Mount the switch on the door frame and the magnet on the door, so they separate when the door opens.
3. Copy this folder to the Pi and train: `python3 train_brain.py`
4. Choose how it knows it is you:
   - **Face check** (`--verify face`): `pip install opencv-contrib-python`. Put photos in `faces/jerimiah/`, `faces/dad/`, `faces/sister/` (a few each, different angles and lighting). Uses the Pi camera.
   - **Phone Bluetooth check** (`--verify ble --owner-mac AA:BB:CC:DD:EE:FF`): checks whether your phone is nearby. Find the MAC in your phone's Bluetooth settings.
   - **Assume owner** (default): skips the check. Fine for early testing.
5. Run it:
   ```bash
   python3 jarvis_door.py --verify face
   ```
6. Start the dashboard alongside it in a second terminal, or set both to start on boot with a systemd service or `crontab -e` (`@reboot`).

Speech uses the first local engine it finds: Piper (put a voice at `voice.onnx`), `espeak-ng`, `espeak`, `say`, or `spd-say`. With none installed it prints the line instead.

## How the brain works

Each sentence becomes a bag-of-words vector: one count per word in the vocabulary. That vector goes through a hidden layer with ReLU, then a softmax that turns the outputs into probabilities for each intent. Training compares those probabilities with the right answer (cross-entropy loss) and uses backpropagation to nudge every weight. After a few hundred passes the network classifies the training commands correctly, and it also handles new phrasings built from words it has seen. A sentence that shares no words with its training data is answered with "unknown" instead of a guess.

To teach it your own phrases, add them to `INTENT_DATA` in `train_brain.py` and retrain.

## Honest limits

- The intent brain reads text. Turning your speech into text needs a separate speech-to-text step (for example Vosk or Whisper, which are existing models) or typed commands from the dashboard.
- Face recognition uses OpenCV's LBPH recognizer, an existing algorithm, trained only on your household's photos. You can replace it later with a face model you train yourself.
- The starter tasks in `tasks.json` are examples. Replace them with your own.
