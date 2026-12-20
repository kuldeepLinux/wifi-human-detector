# 📡 WiFi Human Detector

**Bina camera, bina extra board — sirf WiFi signal se human motion detect karo.**

Jab koi insaan WiFi router aur laptop ke beech move karta hai, signal ki taakat
(RSSI) upar-neeche hoti hai. Ye tool usi badlav (variance) ko monitor karke
batata hai ki room mein motion ho raha hai ya nahi.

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

## 👤 Author

**Kuldeep** ([@kuldeepLinux](https://github.com/kuldeepLinux)) — Certified Ethical Hacker (CEH)

## 📄 License

MIT — dekho [LICENSE](LICENSE)
