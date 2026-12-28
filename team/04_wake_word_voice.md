# 04 — Custom Wake Word ("Jarvis") in PyTorch + Offline Piper TTS

A practical, low-latency voice front-end for Door Jarvis running fully offline on a Raspberry Pi 4/5 or Linux PC.

---

## Part 1: Training a Custom "Jarvis" Wake-Word Model in PyTorch

Pipeline: **1-second 16 kHz mono WAV → 64-bin Log-Mel Spectrogram `(1, 64, 101)` → Small 2D CNN (~45K params) → Binary Wake Probability**.

### 1. Dataset Layout & Recording Tips
```text
data/
├── positive/   # 300–500 clips of "Jarvis" (varied pitch, speed, distance from mic)
└── negative/   # 1,500–3,000 clips: normal speech, silence, room noise, door sounds,
                # plus "hard negatives" ("service", "harvest", "jar", "Charles")
```
- Format: **16 kHz, 16-bit PCM, mono WAV**, padded/cropped to exactly **1.0 second (16,000 samples)**.
- Tip: Augment positives on the fly with random time shifts (±150 ms), gain jitter, and low-volume room noise so 300 real clips behave like 3,000+.

### 2. Feature Extraction & Small CNN (`wake_model.py`)
```python
import torch
import torch.nn as nn
import torchaudio

SAMPLE_RATE = 16000
NUM_SAMPLES = 16000  # 1.0 second

def make_mel_transform():
    return nn.Sequential(
        torchaudio.transforms.MelSpectrogram(
            sample_rate=SAMPLE_RATE,
            n_fft=512,
            win_length=400,   # 25 ms
            hop_length=160,   # 10 ms -> 101 frames for 1s
            n_mels=64,
            f_min=80.0,
            f_max=7600.0,
        ),
        torchaudio.transforms.AmplitudeToDB(top_db=80.0),
    )

class WakeWordCNN(nn.Module):
    """Lightweight CNN (~45K params): input (B, 1, 64, 101) -> output (B, 1) logit."""
    def __init__(self):
        super().__init__()
        self.features = nn.Sequential(
            nn.Conv2d(1, 16, kernel_size=3, padding=1),
            nn.BatchNorm2d(16),
            nn.ReLU(),
            nn.MaxPool2d(2),            # (16, 32, 50)

            nn.Conv2d(16, 32, kernel_size=3, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(),
            nn.MaxPool2d(2),            # (32, 16, 25)

            nn.Conv2d(32, 64, kernel_size=3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(),
            nn.AdaptiveAvgPool2d(1),    # (64, 1, 1)
        )
        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Dropout(0.3),
            nn.Linear(64, 1),
        )

    def forward(self, x):
        return self.classifier(self.features(x)).squeeze(-1)
```

### 3. Minimal Training Loop (`train_wake.py`)
```python
from pathlib import Path
import random, torch, torchaudio
from torch.utils.data import Dataset, DataLoader
from wake_model import WakeWordCNN, make_mel_transform, SAMPLE_RATE, NUM_SAMPLES

class WakeDataset(Dataset):
    def __init__(self, root: Path, augment: bool = False):
        self.items = [(p, 1.0) for p in (root / "positive").glob("*.wav")] + \
                     [(p, 0.0) for p in (root / "negative").glob("*.wav")]
        self.mel = make_mel_transform()
        self.augment = augment
        self.spec_aug = torch.nn.Sequential(
            torchaudio.transforms.FrequencyMasking(8),
            torchaudio.transforms.TimeMasking(12),
        )

    def __len__(self):
        return len(self.items)

    def __getitem__(self, idx):
        path, label = self.items[idx]
        wav, sr = torchaudio.load(path)
        wav = wav.mean(dim=0, keepdim=True)  # mono
        if sr != SAMPLE_RATE:
            wav = torchaudio.functional.resample(wav, sr, SAMPLE_RATE)
        if wav.shape[1] < NUM_SAMPLES:
            wav = torch.nn.functional.pad(wav, (0, NUM_SAMPLES - wav.shape[1]))
        else:
            wav = wav[:, :NUM_SAMPLES]

        if self.augment:
            shift = random.randint(-2400, 2400)  # ±150 ms
            wav = torch.roll(wav, shifts=shift, dims=1)
            wav = wav * random.uniform(0.7, 1.3)

        spec = self.mel(wav)                     # (1, 64, 101)
        spec = (spec - spec.mean()) / (spec.std() + 1e-6)
        if self.augment:
            spec = self.spec_aug(spec)
        return spec, torch.tensor(label, dtype=torch.float32)

# Train (use pos_weight if negatives outnumber positives ~4:1)
device = "cuda" if torch.cuda.is_available() else "cpu"
ds = WakeDataset(Path("data"), augment=True)
loader = DataLoader(ds, batch_size=32, shuffle=True)

model = WakeWordCNN().to(device)
loss_fn = torch.nn.BCEWithLogitsLoss(pos_weight=torch.tensor([3.0], device=device))
opt = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)

for epoch in range(25):
    model.train()
    for x, y in loader:
        x, y = x.to(device), y.to(device)
        opt.zero_grad()
        loss = loss_fn(model(x), y)
        loss.backward()
        opt.step()

# Export to TorchScript for fast CPU deployment on Pi
model.eval().cpu()
scripted = torch.jit.script(model)
scripted.save("jarvis_wake.pt")
```

### 4. Real-Time Sliding-Window Detection on Pi/Linux
- Keep a **1.0 s ring buffer** (`16,000` float32 samples) fed by `sounddevice.InputStream(samplerate=16000, channels=1, blocksize=3200)` (a 200 ms hop = 5 inferences/sec, <3% CPU on a Pi 4).
- **Debounce to kill false wakes:** Require **2 consecutive hops** with `sigmoid(logit) > 0.85`, then apply a **2.0 s cooldown** while Jarvis listens/responds.
- Evaluate on a held-out 1-hour background audio recording and tune the threshold so **False Accepts < 1 per 12 hours**.

---

## Part 2: Fast Offline Text-to-Speech with Piper TTS

[Piper](https://github.com/rhasspy/piper) is a neural VITS-based TTS engine running via ONNX Runtime. It runs completely offline and streams audio in **~100–300 ms** on a Raspberry Pi 4/5 (and <50 ms on a Linux PC).

### 1. Install Piper & Audio Playback
```bash
# System audio playback (ALSA)
sudo apt-get update && sudo apt-get install -y alsa-utils

# Install Piper Python package (works on Linux x86_64 and Pi ARM64)
pip install piper-tts
```
*(Alternatively, grab a prebuilt `piper_linux_aarch64.tar.gz` or `piper_linux_x86_64.tar.gz` binary from the Piper GitHub releases.)*

### 2. Download a "Jarvis-Style" Voice Model
British male voices like `en_GB-alan-medium` or `en_GB-northern_english_male-medium` sound great for Jarvis:
```bash
mkdir -p ~/voices && cd ~/voices
python3 -m piper.download_voices en_GB-alan-medium
# Downloads en_GB-alan-medium.onnx and en_GB-alan-medium.onnx.json
```
*(Use `-low` voices on a Pi Zero 2 W / Pi 3; `-medium` is fast and crisp on Pi 4/5 or Linux PC.)*

### 3. Instant CLI Streaming Test (Lowest Latency)
Piping raw PCM directly into `aplay` starts playback before the full sentence finishes synthesizing:
```bash
echo "Good evening, Jerimiah. The door is unlocked." \
  | piper --model ~/voices/en_GB-alan-medium.onnx --output-raw \
  | aplay -r 22050 -f S16_LE -t raw -
```
*(Check `sample_rate` inside `en_GB-alan-medium.onnx.json`—medium models are typically `22050` Hz, low models `16000` Hz.)*

### 4. Warm-Loaded Python Helper (`tts_piper.py`)
Loading the ONNX model once at startup avoids a ~0.5 s cold-start penalty on every response:
```python
import subprocess
from piper.voice import PiperVoice

class JarvisVoice:
    def __init__(self, model_path: str):
        self.voice = PiperVoice.load(model_path)
        self.sample_rate = self.voice.config.sample_rate

    def speak(self, text: str):
        aplay = subprocess.Popen(
            ["aplay", "-q", "-r", str(self.sample_rate), "-f", "S16_LE", "-t", "raw", "-"],
            stdin=subprocess.PIPE,
        )
        for audio_bytes in self.voice.synthesize_stream_raw(text):
            aplay.stdin.write(audio_bytes)
        aplay.stdin.close()
        aplay.wait()

if __name__ == "__main__":
    tts = JarvisVoice("/home/pi/voices/en_GB-alan-medium.onnx")
    tts.speak("Door Jarvis online and standing by.")
```

---

## Putting It Together (Door Jarvis Voice Loop)
1. **Idle:** `WakeWordCNN` watches 1-second sliding windows every 200 ms.
2. **Wake:** 2 consecutive hits > `0.85` → pause wake-word listener (prevents self-triggering) → play short chime or `"Yes?"` via `JarvisVoice`.
3. **Command & Reply:** Record user speech → transcribe/route to Door Jarvis logic → speak reply via `tts.speak(...)` → resume wake-word listener after a 0.5 s tail buffer.
