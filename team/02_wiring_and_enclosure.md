# Door Jarvis — Wiring & Enclosure Guide

Hardware wiring, pinout reference, door-frame mounting, and enclosure tips for **Raspberry Pi 5** and **Raspberry Pi Zero 2 W** builds.

---

## 1. Quick Hardware Notes (Pi 5 vs. Zero 2 W)

| Subsystem | Raspberry Pi 5 | Raspberry Pi Zero 2 W |
|---|---|---|
| **40-pin GPIO Header** | Standard 40-pin (same pinout) | Standard 40-pin (requires soldered header or hammer header) |
| **Camera Port (CSI)** | Two 22-pin 0.5mm-pitch MIPI CSI/DSI ports (`CAM/DISP 0` & `1`) — needs a **22-pin to 15-pin** Pi 5 camera cable for standard Camera Module 2/3 | Single 22-pin 0.5mm-pitch mini-CSI port — needs a **Zero-style 22-pin to 15-pin** camera cable |
| **Audio Output** | **No built-in 3.5mm jack.** Use a USB speaker, USB-to-3.5mm DAC dongle, Bluetooth speaker, or I2S amp HAT (e.g., MAX98357A) | **No built-in 3.5mm jack.** Use a Micro-USB OTG adapter + USB speaker/USB-to-3.5mm dongle, Bluetooth, or I2S amp |
| **Power Supply** | 5V 5A USB-C PD (official 27W PSU recommended) | 5V 2.5A Micro-USB |
| **Cooling** | Active cooler or ventilated case strongly recommended | Passive airflow is plenty |

> **Voltage safety:** Raspberry Pi GPIO pins are **3.3V logic only** and are **not 5V tolerant**. Never connect a reed switch or pull-up resistor to Pin 2 or Pin 4 (5V).

---

## 2. GPIO Pinout & Magnetic Reed Switch Wiring

A standard normally-open (NO) magnetic reed switch (like the MC-38 door sensor) is unpolarized—either wire can go to GPIO or GND.

### Recommended Pins (identical on Pi 5 and Zero 2 W)

| Signal | Physical Pin | BCM GPIO | Wire Color (suggested) |
|---|---|---|---|
| **3.3V Power** *(optional external pull-up only)* | Pin 1 | — | Red |
| **Ground (GND)** | Pin 9 | — | Black |
| **Reed Switch Input** | Pin 11 | **GPIO 17** | Yellow / White |

### ASCII Wiring Diagram

#### Option A — Simplest (Internal Software Pull-Up)
Good for short wire runs (< 1.5 m / 5 ft) in low-noise indoor environments.

```text
  Raspberry Pi 40-Pin Header (top-left corner, USB ports facing down)
  ===================================================================
       3V3  [ 1] [ 2]  5V
     GPIO2  [ 3] [ 4]  5V
     GPIO3  [ 5] [ 6]  GND
     GPIO4  [ 7] [ 8]  GPIO14
       GND  [ 9] [10]  GPIO15
    GPIO17  [11] [12]  GPIO18
            ...  ...

  Wiring:
                  +-----------------------+
  Pin 11 (GPIO17) o-----------------------+----\
                  |  (internal ~50kΩ            \  [ Magnetic Reed Switch ]
                  |   pull-up enabled            |  (closed when magnet near)
                  |   in software)              /
  Pin  9 (GND)    o-----------------------+----/
                  +-----------------------+
```

#### Option B — Recommended for Long Door-Frame Runs (External Pull-Up + RC Hardware Debounce)
If your reed switch wire runs 2–5 m along a door frame (especially near AC house wiring), add an external **10 kΩ pull-up resistor** to 3.3V and a **0.1 µF (100 nF) ceramic capacitor** across GPIO17 and GND to kill contact bounce and EMI false triggers.

```text
  Pin 1 (3.3V)    o----[ 10 kΩ ]----+-------------------------+
                                    |                         |
  Pin 11 (GPIO17) o-----------------+----[ 1 kΩ ]----+        |
                                    |   (optional    |        |
                                    |   protection)  |        |
                                 [0.1 µF]            \        |
                                 ceramic              \  [ Reed Switch ]
                                    |                  |  (MC-38 / door sensor)
                                    |                 /
  Pin 9 (GND)     o-----------------+----------------+--------+
```

*(If omitting the optional 1 kΩ series protection resistor, connect Pin 11 directly to the junction of the 10 kΩ resistor, 0.1 µF cap, and reed switch.)*

### Logic & Software Debounce (`gpiozero` — works on Pi 5 & Zero 2 W)

- **Door Closed (magnet next to reed):** Switch closed → GPIO 17 reads **LOW (0)** → `is_pressed == True`.
- **Door Open (magnet away):** Switch open → GPIO 17 pulled **HIGH (1)** → `is_pressed == False`.
- Set a software `bounce_time=0.05` (50 ms) to 0.15 (150 ms) to ignore mechanical reed chatter:

```python
from gpiozero import Button
from signal import pause

# pull_up=True uses internal pull-up; still safe if external 10kΩ is fitted
door_sensor = Button(17, pull_up=True, bounce_time=0.1)

door_sensor.when_released = lambda: print("Door OPENED")
door_sensor.when_pressed  = lambda: print("Door CLOSED")

pause()
```

---

## 3. Pi Camera & Audio Wiring Overview

```text
                       +-----------------------------+
  [Reed Switch] ======>| Pin 11 (GPIO17) & Pin 9 GND |
  (on door frame)      |                             |
                       |     Raspberry Pi 5  OR      |=====> [USB-C / Micro-USB]
  [Pi Camera Mod 3] ===| CSI Port (22-pin FPC cable) |       Power Supply
  (15-to-22 pin ribbon)|                             |
                       | USB-A (Pi 5) or             |=====> [USB Speaker] OR
                       | Micro-USB OTG (Zero 2 W)    |       [USB-to-3.5mm Dongle]
                       +-----------------------------+              |
                                                                    v
                                                           [Powered 3.5mm Speaker]
```

### Pi Camera Connection Tips
1. **Power off the Pi** before inserting or removing the CSI ribbon cable.
2. **Check the contact side:** Lift the plastic locking clip gently (~2 mm), slide the 22-pin end fully in so the silver/gold metal contacts face the PCB's contact pins (on Pi 5 `CAM/DISP 0` or `1`, contacts face toward the Ethernet/USB side; on Zero 2 W, contacts face down toward the board), then push the clip straight down.
3. **Cable length:** Keep standard CSI ribbons under **30 cm** for clean signal integrity. Avoid sharp 90° creases—make gentle curved loops instead.
4. **Test command:** `rpicam-hello --list-cameras` (Bookworm / Pi OS).

### Speaker Connection Tips
- **USB-powered 3.5mm speaker + USB audio dongle:** Plug the USB-to-3.5mm audio adapter into a Pi USB port (via OTG adapter on Zero 2 W), then plug the speaker's 3.5mm TRS jack into the green headphone port and its USB power plug into a second USB port (or separate wall adapter if the speaker draws > 500 mA).
- **Single-cable USB speaker:** Simplest option—audio and power over one USB cable, zero analog hum.
- **Test command:** `aplay -l` to list output devices, then `speaker-test -t wav -c 2`.

---

## 4. Practical Door-Frame Mounting Tips

### Reed Switch Placement
- **Wired half (reed switch) goes on the stationary door frame**; **unwired magnet goes on the moving door slab**. Never run wires onto the moving door itself.
- **Best spot:** Top corner on the **latch side** (maximum travel distance when the door cracks open even 2–3 cm, giving instant detection) or top near the center.
- **Gap & alignment:** Align the two housings parallel to each other with a **5–10 mm** gap when closed (most MC-38 switches trigger reliably up to ~15 mm). Test with your script before committing to screws or permanent tape.
- **Wire routing:** Run twisted-pair 22–24 AWG wire (old Ethernet pair or bell wire works great) tucked along the door trim seam using clear cable clips or low-profile adhesive cord channels. Leave a small strain-relief loop before entering the Pi box.

### Camera Placement
- **Mount location:** Either integrated into the Pi box mounted on the wall beside the door frame, or on a short 15–30 cm CSI ribbon tucked neatly above the upper door trim aimed slightly downward toward chest/face height.
- **Avoid backlight washout:** Don't aim the lens straight at an uncovered bright window or porch light; a slight 15–25° downward/inward angle improves face clarity and reduces glare.
- **Rent-friendly mounting:** Use **3M Command Picture Hanging Strips** (Velcro-style) for the enclosure and sensor housings so you can pull the box off for maintenance without stripping paint. Use small #4 wood screws only if permanent mounting is fine.

---

## 5. Simple 3D-Printed & Acrylic Enclosure Tips

Whether printing a quick box in PLA/PETG or assembling a laser-cut / hand-drilled 3 mm acrylic project box:

### Layout & Cutouts Checklist
- [ ] **Power & microSD access:** Cut slots on the bottom or side edge so you can unplug power or swap the microSD card without disassembling the box.
- [ ] **Camera lens window:**
  - Leave a **10–12 mm circular cutout** centered on the lens (wider for wide-angle Camera Module 3 Wide so the bezel doesn't vignette).
  - Mount the camera board on **M2 standoffs** (4–6 mm) behind the faceplate so the lens sits flush—don't put clear acrylic directly over the lens unless it's optical grade, or it will cause haze/reflections.
- [ ] **Reed-switch wire pass-through:** Add a small 4 mm notch or rubber grommet at the bottom/side edge with an internal zip-tie anchor post for strain relief so a tug on the door wire never yanks the GPIO header.
- [ ] **Speaker grille (if speaker is inside the box):** Drill or print a cluster of 3–4 mm holes or slots in front of the speaker cone; otherwise voice responses will sound muffled.
- [ ] **Ventilation:**
  - **Pi 5:** Include top and bottom vent slots (convection airflow) and at least 15–20 mm clearance above the board if using the Official Active Cooler. Print in **PETG** rather than PLA if the Pi 5 will run continuous vision/AI inference near a sunny doorframe.
  - **Zero 2 W:** A few side/top slots are plenty; PLA is fine.
- [ ] **Wall-mount backplate:** Add two **keyhole slots** or external mounting ears on the back panel so the box slides on/off wall screws or sits flat on Command strips.
- [ ] **Wire management inside:** Use female DuPont jumpers secured with a dab of hot glue or a 2-pin JST-XH connector on the reed switch leads so you can disconnect the enclosure from the door-frame wiring in 2 seconds.
