#!/usr/bin/env python3
"""
WiFi RSSI Human Motion Monitor
==============================
Laptop ke WiFi signal (RSSI) ko monitor karke human motion ka andaza lagata hai.
Jab koi insaan router aur laptop ke beech move karta hai, signal ki taakat
(RSSI, dBm mein) upar-neeche hoti hai. Zyada variance = motion.

Usage:
    python3 wifi_detector.py           # asli WiFi signal monitor
    python3 wifi_detector.py --demo    # bina hardware ke simulated demo
    python3 wifi_detector.py --demo --seconds 10

Note: Ye CSI-based detector nahi hai. RSSI method crude hai lekin bina
kisi extra board/hardware ke chalta hai. Asli accurate sensing ke liye
ESP32 + CSI firmware chahiye (README dekho).

Sirf apne khud ke network par use karo.
"""

import argparse
import math
import platform
import random
import re
import statistics
import subprocess
import sys
import time
from collections import deque

# ---------------- RSSI readers (per OS) ----------------

def _run(cmd, timeout=5):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout
    except Exception:
        return ""

def rssi_linux():
    # nmcli: SIGNAL column 0-100 (%) -> approx dBm = pct/2 - 100
    out = _run(["nmcli", "-t", "-f", "IN-USE,SIGNAL,SSID", "dev", "wifi"])
    for line in out.splitlines():
        if line.startswith("*"):
            parts = line.split(":")
            if len(parts) >= 2 and parts[1].isdigit():
                return int(parts[1]) / 2 - 100, parts[2] if len(parts) > 2 else "?"
    # iwconfig fallback: "Signal level=-55 dBm"
    out = _run(["iwconfig"])
    m = re.search(r"Signal level=(-?\d+)\s*dBm", out)
    ssid = re.search(r'ESSID:"([^"]*)"', out)
    if m:
        return float(m.group(1)), ssid.group(1) if ssid else "?"
    # /proc/net/wireless fallback
    try:
        with open("/proc/net/wireless") as f:
            for line in f.readlines()[2:]:
                parts = line.split()
                if len(parts) > 3:
                    return float(parts[3].rstrip(".")), "?"
    except Exception:
        pass
    return None, None

def rssi_windows():
    out = _run(["netsh", "wlan", "show", "interfaces"])
    sig = re.search(r"Signal\s*:\s*(\d+)%", out)
    ssid = re.search(r"^\s*SSID\s*:\s*(.+)$", out, re.M)
    if sig:
        return int(sig.group(1)) / 2 - 100, ssid.group(1).strip() if ssid else "?"
    return None, None

def rssi_macos():
    # 1) wdutil info (naya macOS; kuch versions par sudo chahiye hota hai,
    #    bina sudo ke error aaye to neeche wale fallback chalenge)
    out = _run(["wdutil", "info"])
    m = re.search(r"RSSI\s*:\s*(-?\d+)\s*dBm", out)
    ssid = re.search(r"SSID\s*:\s*(.+)$", out, re.M)
    if m:
        name = ssid.group(1).strip() if ssid else "?"
        return float(m.group(1)), name if name and "<redacted>" not in name else "?"
    # 2) system_profiler fallback (bina sudo chalta hai):
    #    "Signal / Noise: -52 dBm / -88 dBm"
    out = _run(["system_profiler", "SPAirPortDataType"], timeout=15)
    m = re.search(r"Signal / Noise:\s*(-?\d+)\s*dBm", out)
    if m:
        ssid = re.search(r"Current Network Information:\s*\n\s+(.+?):\s*\n", out)
        return float(m.group(1)), ssid.group(1).strip() if ssid else "?"
    # 3) purana airport tool (purane macOS par hi kaam karta hai)
    out = _run(["/System/Library/PrivateFrameworks/Apple80211.framework/"
                "Versions/Current/Resources/airport", "-I"])
    m = re.search(r"agrCtlRSSI:\s*(-?\d+)", out)
    ssid = re.search(r"^\s*SSID:\s*(.+)$", out, re.M)
    if m:
        return float(m.group(1)), ssid.group(1).strip() if ssid else "?"
    return None, None

def read_rssi():
    system = platform.system()
    if system == "Linux":
        return rssi_linux()
    if system == "Windows":
        return rssi_windows()
    if system == "Darwin":
        return rssi_macos()
    return None, None

# ---------------- Demo signal ----------------

class DemoSignal:
    """Simulated RSSI: shant period, phir motion bursts."""
    def __init__(self):
        self.t = 0.0
        self.base = -52.0

    def read(self):
        self.t += 0.5
        # har ~14 second mein 5 second ka motion burst
        phase = self.t % 14
        if 7 <= phase < 12:
            value = self.base + math.sin(self.t * 6) * 7 + random.uniform(-3, 3)
        else:
            value = self.base + math.sin(self.t * 0.8) * 0.8 + random.uniform(-0.6, 0.6)
        return round(value, 1), "DemoWiFi"

# ---------------- Monitor ----------------

def bar(rssi, width=30):
    # -90 dBm = khali, -30 dBm = full
    pct = max(0.0, min(1.0, (rssi + 90) / 60))
    filled = int(pct * width)
    return "█" * filled + "░" * (width - filled), int(pct * 100)

def monitor(demo=False, seconds=0, interval=0.5, threshold=2.5):
    demo_src = DemoSignal() if demo else None
    history = deque(maxlen=12)
    start = time.time()
    print("📡 WiFi Human Motion Monitor" + (" (DEMO MODE)" if demo else ""))
    print("Ctrl+C dabao band karne ke liye\n")
    try:
        while True:
            if demo:
                rssi, ssid = demo_src.read()
            else:
                rssi, ssid = read_rssi()
            if rssi is None:
                print("⚠️  WiFi signal nahi mila. WiFi connected hai? "
                      "Ya --demo mode try karo: python3 wifi_detector.py --demo")
                return 1
            history.append(rssi)
            variance = statistics.pstdev(history) if len(history) > 3 else 0.0
            motion = variance > threshold
            graph, pct = bar(rssi)
            status = "🚨 MOTION DETECTED" if motion else "✅ Still / No motion"
            print(f"\r[{ssid}] {rssi:6.1f} dBm |{graph}| {pct:3d}%  "
                  f"variance {variance:4.1f}  {status}   ", end="", flush=True)
            if seconds and time.time() - start >= seconds:
                print("\n\nDemo khatam. Asli use ke liye: python3 wifi_detector.py")
                return 0
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\nBand kar diya. 👋")
        return 0

def main():
    parser = argparse.ArgumentParser(
        description="WiFi RSSI se human motion detect karo (bina extra hardware)")
    parser.add_argument("--demo", action="store_true",
                        help="simulated signal se chalao, WiFi hardware nahi chahiye")
    parser.add_argument("--seconds", type=int, default=0,
                        help="kitne second chalana hai (0 = jab tak Ctrl+C na dabao)")
    parser.add_argument("--threshold", type=float, default=2.5,
                        help="motion sensitivity (variance threshold, default 2.5)")
    args = parser.parse_args()
    sys.exit(monitor(demo=args.demo, seconds=args.seconds,
                     threshold=args.threshold))

if __name__ == "__main__":
    main()
