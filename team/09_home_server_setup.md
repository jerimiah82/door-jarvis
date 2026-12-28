# 24/7 Bedroom Ubuntu/Linux Home AI Server Setup Guide

A practical step-by-step checklist for running your Jarvis AI server reliably 24/7 on Ubuntu Server (22.04/24.04 LTS) in a bedroom—quiet, low-power, auto-healing, and safely reachable from your phone.

---

## 1. Set a Static Local IP

A fixed LAN IP keeps SSH, phone bookmarks, and API endpoints from breaking after router reboots.

**Easiest option (recommended): Router DHCP Reservation**
- Log in to your router admin page, find your Ubuntu box under Connected Devices, and bind its MAC address to a fixed IP (e.g., `192.168.1.50`).

**Or set it directly on Ubuntu with Netplan:**
1. Find your network interface name and current gateway:
   ```bash
   ip -br a
   ip route | grep default
   ```
2. Edit your Netplan config (filename may vary under `/etc/netplan/`):
   ```bash
   sudo nano /etc/netplan/00-installer-config.yaml
   ```
   Example (replace `enp3s0`, IP, and gateway with yours):
   ```yaml
   network:
     version: 2
     ethernets:
       enp3s0:
         dhcp4: false
         addresses:
           - 192.168.1.50/24
         routes:
           - to: default
             via: 192.168.1.1
         nameservers:
           addresses: [1.1.1.1, 8.8.8.8]
   ```
3. Test safely (auto-reverts after 120s if you lose connection), then apply:
   ```bash
   sudo netplan try
   sudo netplan apply
   ```
4. *(Optional)* Install Avahi so you can also reach it as `jarvis.local`:
   ```bash
   sudo apt update && sudo apt install -y avahi-daemon
   ```

---

## 2. Enable & Harden SSH Access

Manage the server headlessly (no monitor/keyboard needed in the bedroom).

1. Install and enable OpenSSH:
   ```bash
   sudo apt update && sudo apt install -y openssh-server
   sudo systemctl enable --now ssh
   ```
2. From your main PC/laptop, copy your SSH key to the server:
   ```bash
   ssh-keygen -t ed25519   # skip if you already have ~/.ssh/id_ed25519.pub
   ssh-copy-id jerimiah@192.168.1.50
   ```
3. Test key login (`ssh jerimiah@192.168.1.50`), then harden `/etc/ssh/sshd_config.d/99-hardening.conf`:
   ```text
   PermitRootLogin no
   PasswordAuthentication no
   PubkeyAuthentication yes
   ```
   Reload SSH:
   ```bash
   sudo sshd -t && sudo systemctl reload ssh
   ```
4. Turn on the UFW firewall (allow SSH and your Jarvis port only on your local subnet):
   ```bash
   sudo ufw default deny incoming
   sudo ufw default allow outgoing
   sudo ufw allow from 192.168.1.0/24 to any port 22 proto tcp
   sudo ufw allow from 192.168.1.0/24 to any port 8000 proto tcp
   sudo ufw enable
   ```
   *(Adjust `192.168.1.0/24` and port `8000` to match your LAN and Jarvis server.)*

---

## 3. Auto-Start & Auto-Restart Jarvis with `systemd`

`systemd` launches Jarvis on boot and restarts it automatically if it crashes.

1. Create a service file:
   ```bash
   sudo nano /etc/systemd/system/jarvis.service
   ```
   Paste and customize paths/user/command:
   ```ini
   [Unit]
   Description=Jarvis Home AI Server
   After=network-online.target
   Wants=network-online.target

   [Service]
   Type=simple
   User=jerimiah
   WorkingDirectory=/home/jerimiah/door_jarvis
   EnvironmentFile=-/home/jerimiah/door_jarvis/.env
   ExecStart=/home/jerimiah/door_jarvis/.venv/bin/python -m uvicorn main:app --host 0.0.0.0 --port 8000
   Restart=always
   RestartSec=5
   StandardOutput=journal
   StandardError=journal

   [Install]
   WantedBy=multi-user.target
   ```
2. Enable, start, and verify:
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable --now jarvis
   sudo systemctl status jarvis
   ```
3. Useful day-to-day commands:
   ```bash
   journalctl -u jarvis -f          # live logs
   sudo systemctl restart jarvis    # restart after code edits
   ```

---

## 4. Bedroom Idle Power, Noise & Reliability Tips

- **Prevent sleep/suspend:**
  ```bash
  sudo systemctl mask sleep.target suspend.target hibernate.target hybrid-sleep.target
  ```
  If using a laptop, also set `HandleLidSwitch=ignore` in `/etc/systemd/logind.conf` and run `sudo systemctl restart systemd-logind`.
- **Auto-boot after power outage:** In BIOS/UEFI, set **Restore on AC Power Loss** to **Power On**.
- **Keep idle power & heat low:**
  - Install `powertop` (`sudo apt install -y powertop`) to inspect idle draw, and keep the CPU governor on `powersave`/`schedutil`.
  - If using an NVIDIA GPU, enable persistence mode and cap peak wattage to cut fan roar with minimal speed loss:
    ```bash
    sudo nvidia-smi -pm 1
    sudo nvidia-smi -pl 180   # adjust wattage for your GPU model
    ```
  - Unload large local LLMs after idle timeout (e.g., `OLLAMA_KEEP_ALIVE=5m`) so the GPU drops back to quiet P8 idle state.
- **Quiet the hardware:**
  - Set a gentle BIOS fan curve (low RPM below 55°C), keep the box off carpet for airflow, and disable bright case/motherboard LEDs in BIOS.
  - Prefer SSDs over spinning HDDs to eliminate nighttime seek noise.
  - Enable unattended security updates (`sudo apt install -y unattended-upgrades`) and schedule any auto-reboot outside sleeping hours.

---

## 5. Safe Local Network Access from Your Phone

**On home Wi-Fi (LAN-only):**
- Open `http://192.168.1.50:8000` (or `http://jarvis.local:8000`) from your phone browser—UFW already restricts port `8000` to your local subnet so nothing is exposed to the public internet.
- **Never port-forward** Jarvis or SSH directly on your router.

**Away from home (and HTTPS for phone mic access):**
- Mobile browsers block microphone/voice APIs over plain `http://` on non-localhost IPs.
- Install **Tailscale** on both the Ubuntu server and your phone:
  ```bash
  curl -fsSL https://tailscale.com/install.sh | sh
  sudo tailscale up
  ```
- Use **Tailscale Serve** to get automatic, private HTTPS to your Jarvis server without opening any router ports:
  ```bash
  sudo tailscale serve --bg http://127.0.0.1:8000
  ```
- Your phone can then reach Jarvis securely from anywhere (home Wi-Fi or cellular) over `https://<server-name>.<tailnet>.ts.net` with full microphone/PWA support and zero public exposure.
