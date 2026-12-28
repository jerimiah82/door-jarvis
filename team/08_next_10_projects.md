# Next 10 Hardware + Coded Engineering Project Ideas
*Follow-up roadmap after Door Jarvis — spanning Mechanical, Electrical, Software, and Aerospace.*

---

### 1. Desktop Reaction Wheel (Spacecraft Attitude Control)
- **Disciplines:** Aerospace · Mechanical · Electrical · Software
- **Rough Budget:** $55–$90
- **Build Concept:** A 1-axis inverted pendulum / balancing cube powered by a brushless or high-torque DC motor, a 3D-printed weighted flywheel, an MPU-6050 IMU, and an ESP32/Arduino. Uses the exact angular-momentum transfer physics satellites use to rotate in space.
- **Core Engineering Skills Learned:** PID & state-space (LQR) control loops, IMU sensor fusion (complementary/Kalman filtering), rotational inertia CAD calculations, motor driver PWM control.
- **YouTube Title Hook:** *"I Built the Exact Physics That Steers Satellites in Space (For $70)"*

---

### 2. Real-Time Desktop Satellite & ISS Tracker
- **Disciplines:** Aerospace · Mechanical · Software
- **Rough Budget:** $50–$85
- **Build Concept:** A 3D-printed 2-axis pan-tilt pointer driven by two servos or steppers and an ESP32/Raspberry Pi. Pulls live Two-Line Element (TLE) orbital data, computes real-time azimuth and elevation using SGP4 orbital mechanics, and physically points at the ISS or Starlink passes overhead.
- **Core Engineering Skills Learned:** Orbital mechanics (TLEs, SGP4 propagation, coordinate frame transforms), API/networking on microcontrollers, mechanical backlash mitigation, inverse kinematics for pan-tilt rigs.
- **YouTube Title Hook:** *"I Built a Desk Robot That Always Points at the International Space Station"*

---

### 3. Mini Desktop Wind Tunnel with Live Lift & Drag Telemetry
- **Disciplines:** Aerospace · Mechanical · Electrical · Software
- **Rough Budget:** $70–$120
- **Build Concept:** A clear acrylic/foamboard tabletop wind tunnel with a 3D-printed honeycomb flow straightener, high-static-pressure PWM PC fans, and two HX711 load cells measuring lift and drag on swappable 3D-printed airfoils (NACA 0012, cambered, flat plate), streaming live polar plots to a Python dashboard.
- **Core Engineering Skills Learned:** Subsonic aerodynamics, lift/drag coefficient calculation, strain-gauge load cell calibration, serial data acquisition and real-time plotting in Python.
- **YouTube Title Hook:** *"I Built a $90 Wind Tunnel on My Desk to Test Weird Wing Designs"*

---

### 4. Thrust Vector Control (TVC) Gimbal Test Stand (Benchtop)
- **Disciplines:** Aerospace · Mechanical · Electrical · Software
- **Rough Budget:** $85–$140
- **Build Concept:** A 2-axis 3D-printed gimbal mount actuated by fast metal-gear servos, paired with a Teensy/ESP32, IMU, and an electric ducted fan (EDF) on a tethered benchtop test rig. Stabilizes pitch and yaw disturbances automatically—just like a Falcon 9 landing—safely indoors before ever flying.
- **Core Engineering Skills Learned:** Closed-loop flight control, 2-axis gimbal linkage geometry, high-current LiPo/ESC power distribution, real-time telemetry logging and step-response tuning.
- **YouTube Title Hook:** *"I Coded a Mini Falcon 9 Thruster Gimbal That Stabilizes Itself"*

---

### 5. DIY Flight Computer ("Pocket Black Box")
- **Disciplines:** Aerospace · Electrical · Software
- **Rough Budget:** $40–$65
- **Build Concept:** A compact 3D-printed aerodynamic pod housing an ESP32-S3 or RP2040, BMP390 high-precision barometer, 6-axis IMU, GPS module, and microSD logger. Drop-tested, drone-mounted, or flown on a model rocket, then rendered into a 3D flight trajectory + G-force replay in Python.
- **Core Engineering Skills Learned:** Embedded sensor buses (I2C/SPI/UART), high-frequency data logging without dropped frames, barometric altitude & apogee detection algorithms, 3D trajectory visualization.
- **YouTube Title Hook:** *"I Built My Own Rocket Flight Computer From Scratch for $50"*

---

### 6. Automated Sun-Tracking Window Blinds (Door Jarvis Ecosystem)
- **Disciplines:** Mechanical · Electrical · Software
- **Rough Budget:** $40–$70
- **Build Concept:** A 3D-printed bracket and shaft coupler driving existing window blinds with a quiet NEMA 17 stepper (TMC2209 driver) and an ESP32. Reads indoor/outdoor light and temperature sensors to open/close automatically and syncs over MQTT with Door Jarvis.
- **Core Engineering Skills Learned:** Torque sizing and mechanical coupling design, stepper motor microstepping & stall detection, MQTT/Wi-Fi IoT architecture, state machines.
- **YouTube Title Hook:** *"Upgrading My Room to Jarvis Level: Automated Sun-Tracking Blinds"*

---

### 7. Custom Desk Control Deck (From-Scratch PCB)
- **Disciplines:** Electrical · Software · Mechanical
- **Rough Budget:** $35–$65
- **Build Concept:** Your first custom-designed KiCad PCB featuring an RP2040 microcontroller, hot-swap mechanical switches, a rotary encoder, and a small OLED display. Shows live room/PC telemetry and triggers one-tap macros for CAD, coding, video editing, and Door Jarvis commands.
- **Core Engineering Skills Learned:** Schematic capture and 2-layer PCB layout in KiCad, diode switch matrices, USB HID firmware (C++/CircuitPython), snap-fit 3D-printed enclosure design.
- **YouTube Title Hook:** *"I Designed My Own Circuit Board From Scratch (And It Actually Worked)"*

---

### 8. AI Face-Tracking Auto-Aiming Desk Fan
- **Disciplines:** Software · Mechanical · Electrical
- **Rough Budget:** $45–$75
- **Build Concept:** A 2-axis 3D-printed servo turret holding a brushless PWM fan, guided by a Raspberry Pi (or webcam + Python) running lightweight OpenCV/MediaPipe face tracking. Follows you smoothly across the room, adjusts speed by room temperature, and powers down when you leave.
- **Core Engineering Skills Learned:** Real-time computer vision pipelines, pixel-error-to-servo-angle control, smooth motion profiling (avoiding jitter), power isolation between logic and motors.
- **YouTube Title Hook:** *"I Built an AI Desk Fan That Tracks Me Across the Room"*

---

### 9. Ultrasonic Acoustic Levitator (Floating Objects With Sound)
- **Disciplines:** Electrical · Mechanical · Software
- **Rough Budget:** $30–$50
- **Build Concept:** Two opposing 3D-printed parabolic dishes packed with 40 kHz ultrasonic transducers, driven by an Arduino Nano and an L298N H-bridge. Adjusts phase shifts in code to generate standing acoustic waves that levitate foam beads and water droplets in mid-air—and move them up and down.
- **Core Engineering Skills Learned:** Wave interference & standing-wave physics, H-bridge switching & resonant transducer driving, timer-interrupt bit-banging on AVR microcontrollers, precision 3D-printed acoustic focal geometry.
- **YouTube Title Hook:** *"I Built a $40 Tractor Beam That Levitates Water With Sound Waves"*

---

### 10. Autonomous Micro-Mapping Rover (2D Room Scanner)
- **Disciplines:** Mechanical · Electrical · Software
- **Rough Budget:** $65–$110
- **Build Concept:** A palm-sized 3D-printed differential-drive rover with wheel encoders, a servo-swept VL53L0X Time-of-Flight laser distance sensor, and an ESP32. Drives autonomously around a room avoiding obstacles while streaming live distance scans over Wi-Fi to build a 2D floorplan in Python.
- **Core Engineering Skills Learned:** Differential-drive odometry, Time-of-Flight laser ranging, basic occupancy-grid mapping (SLAM fundamentals), WebSocket/UDP real-time telemetry.
- **YouTube Title Hook:** *"I Built a Mini Mars Rover That Maps My Entire Room by Itself"*

---

## Suggested Channel Sequencing
1. **Quick Wins / Momentum (Videos 2–4):** Sun-Tracking Blinds (#6) → Custom PCB Deck (#7) → AI Desk Fan (#8) *(fast turnaround, builds the "Jarvis Room" series)*
2. **Viral Visual Demos (Videos 5–6):** Acoustic Levitator (#9) → ISS Satellite Tracker (#2) *(huge Shorts/TikTok visual payoff)*
3. **Aerospace Flagship Arc (Videos 7–11):** Pocket Flight Computer (#5) → Mini Wind Tunnel (#3) → Reaction Wheel (#1) → Micro-Mapping Rover (#10) → Benchtop TVC Gimbal (#4)
