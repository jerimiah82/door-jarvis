# Door Jarvis + Content Studio — Parts Sourcing & Compatibility Guide

Quick-reference hardware guide for both the **Starter Pi Kit (~$110)** and the **Full Home AI + Video Editing PC (~$600–$900)**.

---

## 1. Starter Door Jarvis Pi Kit (~$100–$125)

Two paths depending on whether the Pi runs everything standalone or acts as a door sensor/audio node talking to a PC:
- **Standalone Door Jarvis:** Raspberry Pi 5 (4GB or 8GB)
- **Thin Door Node (offloading LLM/TTS to your PC):** Raspberry Pi Zero 2 W (~$15–$20, drops total kit cost to ~$65–$85)

| Component | Exact Specs to Look For | Rough Price | Notes / Compatibility |
|---|---|---:|---|
| **Single-Board Computer** | **Raspberry Pi 5 (4GB)** *(or Pi Zero 2 W if PC handles AI)* | $60 *(Pi 5 4GB)* / $15–$20 *(Zero 2 W)* | 4GB Pi 5 handles wake-word, lightweight local TTS (Piper), and API calls smoothly. Step up to 8GB (~$80) only if running heavier local models directly on the Pi. |
| **Power Supply** | **Official 27W USB-C PD (5V/5A)** for Pi 5 *(5V/2.5A micro-USB for Zero 2 W)* | $10–$12 | Pi 5 requires 5V/5A for full USB peripheral power (camera + speaker + mic). |
| **Storage** | **32GB–64GB microSD, Class A2 / U3** (SanDisk Extreme, Samsung PRO Plus) | $8–$12 | A2 rating matters for random I/O speed on Linux. |
| **Door Sensor** | **Wired Magnetic Reed Switch (MC-38, NC or SPDT)** + **Female-to-Female Dupont jumpers** | $5–$10 | Wire one lead to a GPIO pin (software `pull_up`) and one to `GND`. No extra resistors needed. |
| **Camera** | **Pi Camera Module 3** *(with 22-pin mini CSI ribbon)* **OR** **1080p UVC USB Webcam** | $15–$25 | USB webcam is plug-and-play with zero ribbon-cable fragility; Camera Module 3 is cleaner to mount on a door frame. |
| **Speaker & Mic** | **USB-powered mini speaker** (or USB audio adapter + 3.5mm speaker) + **USB lavalier/mini mic** | $15–$25 | **Pi 5 has no 3.5mm audio jack.** USB audio works reliably out of the box without Bluetooth lag. |
| **Cooling (Pi 5)** | **Official Raspberry Pi Active Cooler** | $5 | Prevents thermal throttling during continuous audio/vision loops. |

**Starter Kit Total:** ~$108–$125 with Pi 5 (4GB) | ~$65–$85 with Pi Zero 2 W.

### Common Starter Kit Mistakes to Avoid
1. **Wrong camera ribbon cable:** Both the Pi 5 and Pi Zero 2 W use the **narrow 22-pin CSI connector**, *not* the older wide 15-pin Pi 4 cable. Buy a 22-pin-to-15-pin CSI cable if using a Camera Module 3.
2. **Expecting a 3.5mm headphone jack on Pi 5:** It was removed. Plan for USB audio, a cheap USB sound card, or HDMI audio.
3. **Using a random phone charger:** Standard 5V/3A chargers cause undervoltage warnings, USB disconnects, and SD corruption once a camera and speaker are plugged in.
4. **No software debounce on the reed switch:** Magnetic switches bounce mechanically for 10–50ms; add a ~200ms debounce in code so Door Jarvis doesn't greet you three times per door open.

---

## 2. Full Home AI + YouTube/TikTok Editing PC (~$600–$900)

Built around local AI inference (Ollama 7B–14B models, Whisper STT, Piper/Kokoro TTS, vision) **plus** smooth 1080p/4K editing in DaVinci Resolve or Premiere Pro.

| Component | Exact Specs to Look For | Rough Price | Notes / Compatibility |
|---|---|---:|---|
| **GPU (Priority #1)** | **Used NVIDIA RTX 3060 12GB** *(must be 12GB, NOT 8GB)* | $200–$260 *(used)* | 12GB VRAM fits quantized 8B–14B LLMs + Whisper/TTS simultaneously, plus NVIDIA CUDA & NVENC hardware video encoding. |
| **CPU** | **AMD Ryzen 5 5600 / 7 5700X** (AM4) **OR** **Intel Core i5-12400 / 12600K** (LGA1700, non-F for Quick Sync) | $95–$160 | Intel non-F CPUs include Quick Sync, which accelerates H.264/HEVC timeline playback in video editors. Ryzen 5600/5700X offers great budget multi-core value. |
| **Motherboard** | **B550** (for AM4) or **B660/B760 DDR4** (for LGA1700), mATX/ATX, ≥1x M.2 NVMe, 4x RAM slots | $80–$120 | Match CPU socket and RAM type (DDR4). Wi-Fi built-in saves a dongle if far from the router. |
| **RAM** | **32GB (2×16GB) DDR4-3200 CL16** | $50–$65 | 32GB is the realistic floor for 4K editing + local AI + browser. Always use 2 sticks (dual-channel, slots A2/B2). |
| **Storage** | **1TB M.2 NVMe PCIe Gen3/Gen4 SSD** (WD SN580, Crucial P3 Plus, MP44L) | $55–$75 | Holds OS, AI weights, and active editing scratch. Add a cheap 2TB–4TB HDD ($45–$70) later for raw footage archives. |
| **Power Supply (PSU)** | **650W 80+ Bronze or Gold**, reputable brand (Corsair CX650/RM650, Seasonic, MSI MAG A650BN) | $55–$85 | RTX 3060 draws ~170W (550W min). 650W gives safe efficiency headroom and room for a future GPU upgrade. Must include an 8-pin PCIe GPU cable. |
| **Case + Cooler** | **Mesh-front mATX/ATX case** (2–3 fans included) + **120mm tower cooler** (e.g., Thermalright Assassin X / Peerless Assassin) | $65–$95 | Check max GPU length clearance (most dual-fan RTX 3060s are 200–250mm; triple-fan models reach ~300mm). |

**Full PC Total:** **~$600–$680** (value used/budget mix) to **~$780–$860** (all new except GPU, stronger CPU/cooling).

### Common PC Build & Sourcing Mistakes to Avoid
1. **Buying the RTX 3060 8GB by mistake:** NVIDIA sold a cut-down 8GB model with a narrower 128-bit memory bus. It is significantly slower and runs out of VRAM on local LLMs. Always verify **12GB** on the box/GPU-Z screenshot.
2. **Buying an AMD GPU for a beginner AI build:** Great for gaming per dollar, but local AI tooling (CUDA, PyTorch, Whisper, TTS) and NVENC video export are far smoother out-of-the-box on NVIDIA.
3. **Skimping on RAM (16GB or 1×32GB):** 16GB bottlenecks modern video editors and local AI immediately; a single 32GB stick halves memory bandwidth compared to 2×16GB.
4. **DDR4 vs. DDR5 mismatch:** Confirm your motherboard's exact RAM generation before ordering (AM5 is DDR5-only; LGA1700 has separate DDR4 and DDR5 boards).
5. **Cheap no-name PSUs:** Never save $20 on an off-brand power supply—it's the one part that can kill the whole rig. Stick to known models (650W 80+ Bronze/Gold).
6. **Buying a used GPU without verification:** On eBay/Facebook Marketplace/r/hardwareswap, ask for a timestamped photo + GPU-Z or short FurMark run confirming 12GB VRAM, healthy fans, and load temps under ~78°C. Prefer buyer-protected platforms (eBay, PayPal Goods & Services).
