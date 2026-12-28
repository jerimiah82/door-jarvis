# Door Jarvis — Bluetooth (BLE) & Wi-Fi Phone Presence Backup

A practical guide and drop-in Python module for using Jerimiah's phone over **Bluetooth Low Energy (BLE)** and **local Wi-Fi** as a second-factor check or low-light fallback alongside face recognition.

---

## 1. Why Combine BLE + Wi-Fi with Face Recognition?

Face recognition struggles in three common doorway scenarios:
- **Low light / harsh backlighting** (nighttime entry, porch light behind you)
- **Occlusions** (hoodie, hat, glasses, carrying boxes)
- **Fast walk-bys** (motion blur)

Pairing face recognition with phone presence gives you two complementary signals:
| Signal | Range | Speed | Best Role |
|---|---|---|---|
| **BLE RSSI** | ~1–10 m (tunable by dBm) | Fast (~1–3 s) | **Doorway proximity** — proves the phone is right at the door |
| **Wi-Fi LAN (IP/ARP)** | Whole house / driveway | Medium (~2–5 s) | **Home-network presence** — confirms the phone is on your Wi-Fi |

> **Security note:** Standard BLE beacons and LAN IPs can be spoofed. Use this as a **greeting/personalization fallback** and **second factor with face recognition**, not as a standalone physical lock trigger without cryptographic auth.

---

## 2. Handling Modern Phone MAC Randomization (Crucial!)

iOS and Android randomize both Wi-Fi and BLE MAC addresses by default, which breaks naive MAC-address scanners. Fix both up front:

### Wi-Fi Fix (2 minutes)
1. **On the phone:** Turn off randomized MAC for your home Wi-Fi only:
   - **iOS:** Settings → Wi-Fi → *(i)* next to home network → **Private Wi-Fi Address → Off**
   - **Android:** Settings → Network & Internet → Wi-Fi → home network → Privacy → **Use device MAC**
2. **On your router:** Create a **DHCP reservation** so Jerimiah's phone always gets the same local IP (e.g., `192.168.1.50`).

### BLE Fix (pick one)
- **Option A (Easiest & most reliable):** Broadcast a fixed **iBeacon / BLE Service UUID** from your phone using the **Home Assistant Companion App** (BLE Transmitter sensor) or a lightweight iBeacon app. Scan for that UUID instead of a MAC address.
- **Option B (No phone app):** Use a cheap static-MAC BLE tag/fob (e.g., ESP32 beacon or non-rotating BLE keytag) on your keys.
- **Option C (Advanced, zero app):** Pair the phone once and match its rotating BLE address using its **Identity Resolving Key (IRK)** (how ESPresense / Bermuda work).

---

## 3. Fusion Logic with Face Recognition

Use a tiered confidence rule so BLE/Wi-Fi strengthens recognition without causing false positives when you're just sitting on the couch near the door:

1. **Strong face match (`face_score >= 0.70`):** Recognized as Jerimiah immediately.
2. **Low-light / partial face (`0.45 <= face_score < 0.70`) + (`ble_near` or `wifi_home`):** Promote to **Jerimiah** (phone breaks the tie).
3. **No face / pitch dark (`face_score < 0.45`) + `ble_near` (RSSI ≥ `-68 dBm`) + door/motion trigger:**
   - Treat as **likely Jerimiah** for greeting/lights, and optionally turn on the entry light to grab a clean face frame.
4. **Cooldown / hysteresis:** Keep a `seen_recently` TTL (e.g., 60–90 s) so brief BLE packet drops don't flicker presence, and require a departure gap (e.g., > 2 min away) before re-firing "Welcome home" greetings.

---

## 4. Drop-In Python Snippet (`presence_backup.py`)

### Install dependency
```bash
pip install bleak
```

On Linux/Raspberry Pi, grant Python Bluetooth scan capability (so you don't have to run as root):
```bash
sudo setcap cap_net_raw,cap_net_admin+eip "$(readlink -f "$(which python3)")"
```

### Code
```python
"""
Door Jarvis — BLE + Wi-Fi Phone Presence Backup
Requires: pip install bleak
"""

import asyncio
import platform
import subprocess
import time
from dataclasses import dataclass
from typing import Optional
from bleak import BleakScanner

# --- Configuration (edit for Jerimiah's setup) ---
PHONE_STATIC_IP = "192.168.1.50"          # Router DHCP reservation for phone
PHONE_WIFI_MAC = "aa:bb:cc:dd:ee:ff"      # Optional: lowercase MAC for ARP verification
BLE_TARGET_UUID = "0000feed-0000-1000-8000-00805f9b34fb"  # Custom BLE service UUID (lowercase)
BLE_TARGET_NAME = "Jerimiah-Beacon"       # Optional fallback local name match
BLE_RSSI_THRESHOLD = -70                  # dBm: -60 = right at door, -75 = few meters away
PRESENCE_TTL_SEC = 90.0                   # Keep presence warm across missed scans


@dataclass
class PresenceState:
    ble_near: bool = False
    ble_rssi: Optional[int] = None
    ble_last_seen: float = 0.0
    wifi_home: bool = False
    wifi_last_seen: float = 0.0

    @property
    def is_present(self) -> bool:
        now = time.time()
        return (
            (now - self.ble_last_seen) <= PRESENCE_TTL_SEC
            or (now - self.wifi_last_seen) <= PRESENCE_TTL_SEC
        )


class PresenceDetector:
    def __init__(self) -> None:
        self.state = PresenceState()

    async def scan_ble_once(self, timeout: float = 3.0) -> None:
        """Scan BLE advertisements and update proximity state."""
        devices = await BleakScanner.discover(timeout=timeout, return_adv=True)
        now = time.time()
        matched_rssi: Optional[int] = None

        for _addr, (device, adv) in devices.items():
            uuids = [u.lower() for u in (adv.service_uuids or [])]
            name = (device.name or adv.local_name or "").strip()

            if (BLE_TARGET_UUID and BLE_TARGET_UUID in uuids) or (
                BLE_TARGET_NAME and name == BLE_TARGET_NAME
            ):
                if matched_rssi is None or adv.rssi > matched_rssi:
                    matched_rssi = adv.rssi

        self.state.ble_rssi = matched_rssi
        if matched_rssi is not None and matched_rssi >= BLE_RSSI_THRESHOLD:
            self.state.ble_near = True
            self.state.ble_last_seen = now
        else:
            self.state.ble_near = (now - self.state.ble_last_seen) <= PRESENCE_TTL_SEC

    def check_wifi_once(self) -> None:
        """Ping the phone's reserved LAN IP and optionally verify its ARP entry."""
        now = time.time()
        is_win = platform.system().lower() == "windows"
        ping_cmd = (
            ["ping", "-n", "1", "-w", "1000", PHONE_STATIC_IP]
            if is_win
            else ["ping", "-c", "1", "-W", "1", PHONE_STATIC_IP]
        )
        ping_ok = subprocess.run(
            ping_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        ).returncode == 0

        arp_ok = False
        if PHONE_WIFI_MAC:
            arp_cmd = ["arp", "-a"] if is_win else ["ip", "neigh", "show", PHONE_STATIC_IP]
            res = subprocess.run(arp_cmd, capture_output=True, text=True)
            out = res.stdout.lower()
            arp_ok = (PHONE_WIFI_MAC in out) and ("failed" not in out)

        if ping_ok or arp_ok:
            self.state.wifi_home = True
            self.state.wifi_last_seen = now
        else:
            self.state.wifi_home = (now - self.state.wifi_last_seen) <= PRESENCE_TTL_SEC

    async def refresh(self) -> PresenceState:
        """Run BLE scan and Wi-Fi check concurrently."""
        await asyncio.gather(
            self.scan_ble_once(timeout=3.0),
            asyncio.to_thread(self.check_wifi_once),
        )
        return self.state


def decide_identity(face_score: float, presence: PresenceState) -> tuple[str, str]:
    """
    Combine face recognition confidence (0.0–1.0) with phone presence.
    Returns: (identity, reason)
    """
    if face_score >= 0.70:
        return "Jerimiah", "face_high_confidence"

    if face_score >= 0.45 and (presence.ble_near or presence.wifi_home):
        return "Jerimiah", f"low_light_face_plus_phone(rssi={presence.ble_rssi}, wifi={presence.wifi_home})"

    if presence.ble_near and (presence.ble_rssi is not None and presence.ble_rssi >= -65):
        return "Jerimiah", f"ble_doorway_fallback(rssi={presence.ble_rssi})"

    return "Unknown", "insufficient_confidence"


async def main() -> None:
    detector = PresenceDetector()
    print("Running Door Jarvis presence check...")
    state = await detector.refresh()
    print("Presence:", state)

    # Example low-light frame where face recognition only scores 0.52
    identity, reason = decide_identity(face_score=0.52, presence=state)
    print(f"Decision -> {identity} ({reason})")


if __name__ == "__main__":
    asyncio.run(main())
```

---

## 5. Quick Calibration Checklist

1. **Measure doorway RSSI:** Stand at the door with your phone in your pocket and run `presence_backup.py` 5 times. Set `BLE_RSSI_THRESHOLD` about **5 dBm below** the average reading (usually `-65` to `-72 dBm`).
2. **Test deep-sleep Wi-Fi:** iPhones pause Wi-Fi pings when locked for long periods; BLE is much more responsive at the doorway, while Wi-Fi is best as a secondary confirmation once the screen wakes or the phone connects on arrival.
3. **Run as a background loop:** Have Door Jarvis refresh `PresenceDetector` every 3–5 seconds in a background asyncio task so `decide_identity()` is instant (0 ms wait) when the camera detects motion.
