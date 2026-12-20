#!/usr/bin/env python3
"""
WiFi Human Detector — Real Map Dashboard
=========================================
Asli WiFi RSSI signal padh ke browser mein top-down room map par
live human position/status dikhata hai.

Usage:
    python3 real_map.py           # asli WiFi signal
    python3 real_map.py --demo    # bina WiFi ke simulated signal
    python3 real_map.py --port 8765

Phir browser mein kholo: http://localhost:8765

Sirf apne khud ke network par use karo.
"""

import argparse
import json
import math
import statistics
import sys
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from wifi_detector import DemoSignal, read_rssi

STATE = {"rssi": None, "ssid": None, "variance": 0.0,
         "motion": False, "status": "No Signal", "demo": False}
HISTORY = deque(maxlen=12)
LOCK = threading.Lock()


def sampler(demo=False, threshold=2.5):
    demo_src = DemoSignal() if demo else None
    while True:
        rssi, ssid = demo_src.read() if demo else read_rssi()
        with LOCK:
            STATE["demo"] = demo
            if rssi is None:
                STATE.update(rssi=None, ssid=None, variance=0.0,
                             motion=False, status="No Signal")
                HISTORY.clear()
            else:
                HISTORY.append(rssi)
                variance = statistics.pstdev(HISTORY) if len(HISTORY) > 3 else 0.0
                motion = variance > threshold
                STATE.update(rssi=round(rssi, 1), ssid=ssid,
                             variance=round(variance, 2), motion=motion,
                             status="Motion Detected" if motion else "Still")
        time.sleep(0.5)


PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#0a0e14">
<title>WiFi Human Detector — Real Map</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#0a0e14;color:#e6edf3;
font-family:system-ui,sans-serif;text-align:center;padding:12px}
h1{font-size:20px;margin:8px 0 2px}.sub{color:#8b949e;font-size:13px;margin-bottom:12px}
#map{position:relative;width:min(94vw,560px);aspect-ratio:4/3;margin:0 auto;
background:#11161f;border:4px solid #e6edf3;border-radius:6px;overflow:hidden;
background-image:linear-gradient(#ffffff14 1px,transparent 1px),
linear-gradient(90deg,#ffffff14 1px,transparent 1px);background-size:10% 13.33%}
.furn{position:absolute;background:#1f6feb33;border:1.5px solid #1f6feb;
border-radius:4px;font-size:11px;display:flex;align-items:center;
justify-content:center;color:#9ecbff}
#door{position:absolute;bottom:-4px;left:44%;width:14%;height:8px;background:#0a0e14}
#router{position:absolute;left:4%;top:5%;font-size:24px;transform:translate(-50%,-50%)}
#ring{position:absolute;border:2px dashed #00ffaa88;border-radius:50%;
transform:translate(-50%,-50%);pointer-events:none}
#human{position:absolute;width:22px;height:22px;border-radius:50%;background:#00ffaa;
box-shadow:0 0 18px #00ffaa;transform:translate(-50%,-50%);
transition:left .5s linear,top .5s linear}
#human::after{content:"🧍";position:absolute;left:50%;top:-26px;
transform:translateX(-50%);font-size:20px}
#status{margin:14px auto;max-width:560px;padding:12px;background:#11161f;
border:1px solid #30363d;border-radius:12px;font-size:16px}
#detail{color:#8b949e;font-size:13px;margin-top:4px}
canvas{width:min(94vw,560px);background:#0d1117;border:1px solid #30363d;border-radius:12px}
.note{color:#8b949e;font-size:12px;max-width:560px;margin:12px auto;line-height:1.5}
</style></head><body>
<h1>📡 WiFi Human Detector — Real Map</h1>
<div class="sub" id="mode">Live RSSI sensing · by Kuldeep</div>
<div id="map">
<div class="furn" style="left:3%;top:62%;width:34%;height:30%">🛏️ Bed</div>
<div class="furn" style="left:62%;top:6%;width:34%;height:22%">🪑 Table</div>
<div class="furn" style="left:64%;top:66%;width:32%;height:26%">🛋️ Sofa</div>
<div class="furn" style="left:42%;top:4%;width:16%;height:26%">🚪 Wardrobe</div>
<div id="door"></div><div id="ring"></div>
<div id="router">📶</div><div id="human"></div>
</div>
<div id="status">Status: <b id="st">Connecting…</b><div id="detail"></div></div>
<canvas id="graph" width="560" height="110"></canvas>
<p class="note">Ye asli WiFi RSSI signal par chalta hai. Insaan move kare to signal
variance badhta hai aur dot map par harkat karta hai. Position andaza hai —
accurate position ke liye ESP32 + CSI chahiye.</p>
<script>
const human=document.getElementById('human'),ring=document.getElementById('ring'),
st=document.getElementById('st'),detail=document.getElementById('detail'),
cv=document.getElementById('graph'),ctx=cv.getContext('2d');
let hist=[],angle=0.8,x=55,y=45;
async function poll(){
 try{
  const d=await (await fetch('/data')).json();
  document.getElementById('mode').textContent=
    (d.demo?'🎮 Demo mode · simulated signal':'📶 Live WiFi: '+(d.ssid||'?'))+' · by Kuldeep';
  if(d.rssi===null){
    st.textContent='⚠️ No Signal';st.style.color='#ffaa00';
    detail.textContent='WiFi connected hai? Ya --demo mode chalao.';
    human.style.opacity=.25;return;
  }
  human.style.opacity=1;
  // RSSI se distance ka andaza: -40 dBm paas, -85 dBm door
  const dist=Math.max(12,Math.min(88,(-d.rssi-35)*1.7));
  if(d.motion) angle+=(Math.random()-0.35)*0.9; else angle+=0.02;
  const tx=6+Math.cos(angle)*dist*0.92, ty=8+Math.abs(Math.sin(angle))*dist*0.82;
  x+=(tx-x)*0.45; y+=(ty-y)*0.45;
  human.style.left=x+'%';human.style.top=y+'%';
  ring.style.left='6%';ring.style.top='8%';
  ring.style.width=(dist*1.85)+'%';ring.style.aspectRatio='1';
  st.textContent=d.motion?'🚨 Motion Detected':'✅ Still';
  st.style.color=d.motion?'#ff5555':'#00ffaa';
  detail.textContent='RSSI '+d.rssi+' dBm · Variance '+d.variance+
    ' · Distance ~'+(dist/18).toFixed(1)+' m';
  hist.push(d.rssi); if(hist.length>140)hist.shift();
  ctx.clearRect(0,0,560,110);ctx.strokeStyle='#00ffaa';ctx.lineWidth=2;ctx.beginPath();
  hist.forEach((v,i)=>{const X=i*4,Y=100-(v+95)*1.4;i?ctx.lineTo(X,Y):ctx.moveTo(X,Y)});
  ctx.stroke();ctx.fillStyle='#8b949e';ctx.font='11px sans-serif';
  ctx.fillText('RSSI (dBm)',8,14);
 }catch(e){st.textContent='⚠️ Server band hai';st.style.color='#ffaa00';}
}
setInterval(poll,500);poll();
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/data":
            with LOCK:
                body = json.dumps(STATE).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
        elif self.path in ("/", "/index.html"):
            body = PAGE.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
        else:
            self.send_response(404)
            body = b"Not found"
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def main():
    parser = argparse.ArgumentParser(description="WiFi Human Detector real map dashboard")
    parser.add_argument("--demo", action="store_true",
                        help="simulated signal, WiFi hardware nahi chahiye")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--threshold", type=float, default=2.5,
                        help="motion sensitivity (variance threshold)")
    args = parser.parse_args()

    threading.Thread(target=sampler, args=(args.demo, args.threshold),
                     daemon=True).start()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print("📡 WiFi Human Detector — Real Map" + (" (DEMO)" if args.demo else ""))
    print(f"Browser mein kholo: http://localhost:{args.port}")
    print("Band karne ke liye Ctrl+C")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nBand kar diya. 👋")
    return 0


if __name__ == "__main__":
    sys.exit(main())
