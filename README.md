# 📡 WiFi Human Detector — Detect Human Motion Using WiFi Signals (No Camera)

**WiFi human detector in Python: detect human presence and motion in a room using only WiFi RSSI signal strength — no camera, no ESP32 board, no extra hardware.**

This open-source WiFi motion detection tool monitors WiFi signal variance on your laptop (Linux, Windows, macOS) and shows a live room-map dashboard with motion status, RSSI graph and distance estimate. Keywords: wifi human detection, wifi motion detector, wifi presence detection, RSSI sensing, wifi radar, human detection without camera, python wifi tool.

**Live demo:** https://kuldeeplinux.github.io/wifi-human-detector/

> Bina camera, bina extra board — sirf WiFi signal se human motion detect karo.


![Python](https://img.shields.io/badge/Python-3.8%2B-blue) ![License](https://img.shields.io/badge/License-MIT-green) ![Platform](https://img.shields.io/badge/Platform-Linux%20%7C%20Windows%20%7C%20macOS-lightgrey)

## ✨ Features

- 🖥️ **Live terminal dashboard** — signal graph, percentage, variance, motion status
- 🎮 **Demo mode** — bina WiFi hardware ke simulated signal se try karo
- 💻 **Cross-platform** — Linux (`nmcli`/`iwconfig`), Windows (`netsh`), macOS (`airport`)
- 📦 **Zero dependencies** — sirf Python standard library
- 🎚️ **Adjustable sensitivity** — `--threshold` se motion sensitivity badlo

## 🚀 Kaise Chalaye

```bash
git clone https://github.com/kuldeepLinux/wifi-human-detector.git
cd wifi-human-detector

# Asli WiFi signal monitor (laptop WiFi se connected hona chahiye)
python3 wifi_detector.py

# Demo mode — koi bhi, kahin bhi try kar sakta hai
python3 wifi_detector.py --demo

# 30 second ke liye chalao
python3 wifi_detector.py --demo --seconds 30

# Zyada sensitive banao (kam threshold = jaldi motion pakdega)
python3 wifi_detector.py --threshold 1.5
```

Band karne ke liye `Ctrl+C` dabao.

## 🗺️ Real Map Dashboard (Browser)

Asli WiFi signal ke saath top-down room map par live human dot dekho:

```bash
# Real mode — asli WiFi RSSI signal
python3 real_map.py

# Demo mode — bina WiFi ke simulated signal
python3 real_map.py --demo
```

Phir browser mein kholo: **http://localhost:8765**

Map par grid, deewarein, darwaza, Bed/Table/Sofa/Wardrobe, router position aur
signal ke hisaab se move karta human dot dikhega. Status (Motion Detected /
Still / No Signal), RSSI, variance, distance ka andaza aur live RSSI graph
bhi hai. Page har 500ms mein server se fresh data leta hai.

## 🔬 Kaise Kaam Karta Hai

```
Router 📶 ~~~ WiFi signal ~~~ 💻 Laptop
                  🧍 insaan move kare to signal badalta hai
```

1. Har 0.5 second mein current RSSI (dBm) padhta hai
2. Pichle readings ka **standard deviation (variance)** nikalta hai
3. Variance threshold se zyada → **🚨 MOTION DETECTED**
4. Variance kam → **✅ Still / No motion**

## ⚠️ Sachai — RSSI vs CSI

Ye tool **RSSI-based** hai. Phone/laptop ka WiFi chip CSI (Channel State
Information) data nahi deta, isliye:

| | RSSI (ye tool) | CSI (ESP32 board) |
|---|---|---|
| Hardware | Sirf laptop | ESP32 board (~₹400-600) |
| Accuracy | Crude — motion ka andaza | High — position, pose tak |
| Setup | 1 command | Firmware flash + setup |

Asli accurate WiFi sensing ke liye ESP32 par
[espectre](https://github.com/francescopace/espectre) jaisa CSI firmware
use hota hai. Ye tool bina board ke shuruaat karne ke liye hai.

## 🛡️ Disclaimer

Sirf **apne khud ke network aur apni jagah** par use karo. Kisi aur ki
privacy mein dakhal dene ke liye iska istemal mat karo.

## 🔍 Related Searches

wifi human detector · wifi motion detection python · detect human through wifi · wifi presence sensor · RSSI motion detection · wifi radar tool · camera-free human detection

## 👤 Author

**Kuldeep** ([@kuldeepLinux](https://github.com/kuldeepLinux)) — Certified Ethical Hacker (CEH)

## 📄 License

MIT — dekho [LICENSE](LICENSE)
