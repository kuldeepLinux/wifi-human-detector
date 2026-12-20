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

STATE = {"rssi": None, "ssid": None, "variance": 0.0, "distance": None,
         "motion": False, "status": "No Signal", "demo": False,
         "seq": 0, "ts": 0, "logs": []}
HISTORY = deque(maxlen=16)
LOCK = threading.Lock()
_smooth = None
_still_count = 0
_last_log_rssi = None
_last_log_time = 0.0


def _log(msg):
    STATE["logs"] = (STATE["logs"] + [
        {"time": time.strftime("%H:%M:%S"), "msg": msg}])[-30:]


def _distance_m(rssi):
    # Log-distance path loss: -40 dBm @1m, exponent 2.5 (indoor)
    return round(max(0.3, min(15.0, 10 ** ((-40 - rssi) / 25))), 1)


def sampler(demo=False, threshold=1.0):
    """Background thread: lagatar sample lo, cache STATE mein rakho.
    Mac par system_profiler slow hai, isliye /data kabhi block nahi hota."""
    global _smooth, _still_count, _last_log_rssi, _last_log_time
    demo_src = DemoSignal() if demo else None
    while True:
        rssi, ssid = demo_src.read() if demo else read_rssi()
        now = time.time()
        with LOCK:
            STATE["demo"] = demo
            STATE["seq"] += 1
            STATE["ts"] = int(now * 1000)
            if rssi is None:
                if STATE["status"] != "No Signal":
                    _log("⚠️ Signal gaya")
                STATE.update(rssi=None, ssid=None, variance=0.0, distance=None,
                             motion=False, status="No Signal")
                HISTORY.clear(); _smooth = None
            else:
                jump = abs(rssi - HISTORY[-1]) if HISTORY else 0
                HISTORY.append(rssi)
                _smooth = rssi if _smooth is None else _smooth * 0.6 + rssi * 0.4
                variance = statistics.pstdev(HISTORY) if len(HISTORY) > 3 else 0.0
                raw_motion = variance > threshold or jump >= 3
                # Hysteresis: motion band tabhi jab lagatar 2 sample shant hon
                if raw_motion:
                    motion, _still_count = True, 0
                elif variance < threshold * 0.6:
                    _still_count += 1
                    motion = STATE["motion"] and _still_count < 2
                else:
                    motion = STATE["motion"]
                status = "Motion Detected" if motion else "Still"
                if status != STATE["status"] and STATE["status"] != "No Signal":
                    _log(("🚨 Motion Detected" if motion else "✅ Still")
                         + f" · {round(_smooth)} dBm")
                    _last_log_rssi, _last_log_time = _smooth, now
                elif (_last_log_rssi is None or
                      (abs(_smooth - _last_log_rssi) >= 3 and now - _last_log_time > 3)):
                    _log(f"📶 RSSI {round(_smooth)} dBm · ~{_distance_m(_smooth)} m")
                    _last_log_rssi, _last_log_time = _smooth, now
                STATE.update(rssi=round(_smooth, 1), ssid=ssid,
                             variance=round(variance, 2), motion=motion,
                             distance=_distance_m(_smooth), status=status)
        time.sleep(0.15 if demo else 0.05)


PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#0a0e14">
<title>WiFi Human Detector — Real Map</title>
<style>
*{box-sizing:border-box}body{margin:0;background:radial-gradient(1000px 600px at 50% -10%,#16233a,#0a0e14);color:#e6edf3;
font-family:system-ui,-apple-system,sans-serif;text-align:center;padding:14px}
h1{font-size:22px;margin:8px 0 2px}.sub{color:#8b949e;font-size:13px;margin-bottom:14px}
#map{position:relative;width:min(94vw,580px);aspect-ratio:4/3;margin:0 auto;border-radius:10px;overflow:hidden;
background:linear-gradient(160deg,#182233,#101826);
background-image:linear-gradient(#ffffff10 1px,transparent 1px),linear-gradient(90deg,#ffffff10 1px,transparent 1px),linear-gradient(160deg,#182233,#101826);
background-size:10% 13.33%,10% 13.33%,cover;
border:6px solid #d7dee8;box-shadow:0 18px 50px #000a,inset 0 0 0 2px #7d8aa0}
.furn{position:absolute;border-radius:8px;font-size:12px;font-weight:600;display:flex;flex-direction:column;gap:2px;
align-items:center;justify-content:center;color:#dbeafe;box-shadow:inset 0 0 0 1.5px #ffffff33,0 4px 10px #0006}
.furn .ic{font-size:22px}
#bed{left:3%;top:60%;width:32%;height:33%;background:linear-gradient(150deg,#2456a6,#173a73)}
#table{left:63%;top:5%;width:33%;height:23%;background:linear-gradient(150deg,#7a4a21,#54300f)}
#sofa{left:63%;top:64%;width:33%;height:29%;background:linear-gradient(150deg,#5b3a8c,#3c2566)}
#ward{left:40%;top:3%;width:17%;height:28%;background:linear-gradient(150deg,#3d4b63,#263145)}
#tv{left:40%;top:88%;width:20%;height:9%;background:#0b0f16;color:#9ecbff;font-size:11px}
#window{position:absolute;top:-6px;left:12%;width:22%;height:12px;background:repeating-linear-gradient(90deg,#7dd3fc 0 14px,#0ea5e9 14px 16px);border-radius:3px}
#door{position:absolute;bottom:-6px;left:44%;width:15%;height:12px;background:#0a0e14}
#doorarc{position:absolute;bottom:0;left:44%;width:15%;aspect-ratio:1;border:2px dashed #ffffff44;border-bottom:0;border-left:0;border-radius:0 100% 0 0}
#router{position:absolute;left:7%;top:9%;font-size:26px;transform:translate(-50%,-50%);z-index:3;filter:drop-shadow(0 0 8px #00ffaa)}
.wave{position:absolute;left:7%;top:9%;border:2px solid #00ffaa;border-radius:50%;transform:translate(-50%,-50%);
animation:wave 2.4s ease-out infinite;pointer-events:none}
@keyframes wave{0%{width:10px;height:10px;opacity:.8}100%{width:190px;height:190px;opacity:0}}
#human{position:absolute;width:26px;height:26px;border-radius:50%;background:#00ffaa;z-index:4;
box-shadow:0 0 0 6px #00ffaa33,0 0 22px #00ffaa;transform:translate(-50%,-50%);
transition:background .3s}
#human::after{content:"🧍";position:absolute;left:50%;top:-30px;transform:translateX(-50%);font-size:24px}
#human.motion{background:#ff4444;box-shadow:0 0 0 8px #ff444433,0 0 26px #ff4444;animation:shake .35s infinite}
@keyframes shake{0%,100%{margin-left:0}25%{margin-left:-3px}75%{margin-left:3px}}
#status{margin:14px auto;max-width:580px;padding:14px;background:#11161fcc;border:1px solid #30363d;border-radius:14px}
#st{font-size:22px;font-weight:800}
.pills{display:flex;gap:8px;justify-content:center;flex-wrap:wrap;margin-top:10px}
.pill{background:#0d1420;border:1px solid #2b3a52;border-radius:999px;padding:6px 14px;font-size:14px}
.pill b{color:#00ffaa}
canvas{width:min(94vw,580px);background:#0d1117;border:1px solid #30363d;border-radius:12px}
#log{margin:12px auto;max-width:580px;text-align:left;background:#0d1117;border:1px solid #30363d;border-radius:12px;padding:10px 14px;height:150px;overflow-y:auto;font-size:13px;line-height:1.7}
#log b{color:#8b949e;font-weight:500;margin-right:8px}
#log .m{color:#ff7777}#log .s{color:#00ffaa}
.note{color:#8b949e;font-size:12px;max-width:580px;margin:12px auto;line-height:1.5}
</style></head><body>
<h1>📡 WiFi Human Detector — Real Map</h1>
<div class="sub" id="mode">Live RSSI sensing · by Kuldeep</div>
<div id="map">
<div id="window"></div>
<div class="furn" id="bed"><span class="ic">🛏️</span>Bed</div>
<div class="furn" id="table"><span class="ic">🪑</span>Table</div>
<div class="furn" id="sofa"><span class="ic">🛋️</span>Sofa</div>
<div class="furn" id="ward"><span class="ic">🚪</span>Wardrobe</div>
<div class="furn" id="tv">📺 TV</div>
<div id="door"></div><div id="doorarc"></div>
<div class="wave"></div><div class="wave" style="animation-delay:.8s"></div><div class="wave" style="animation-delay:1.6s"></div>
<div id="router">📶</div><div id="human" style="left:50%;top:48%"></div>
</div>
<div id="status"><span id="st">Connecting…</span>
<div class="pills"><span class="pill">RSSI <b id="pr">–</b></span>
<span class="pill">Variance <b id="pv">–</b></span>
<span class="pill">Distance <b id="pd">–</b></span></div></div>
<canvas id="graph" width="580" height="110"></canvas>
<div id="log"></div>
<p class="note">Ye asli WiFi RSSI signal par chalta hai. Insaan hile to signal badalta hai,
dot laal hokar map par harkat karta hai. Position andaza hai — accurate position ke liye ESP32 + CSI chahiye.</p>
<script>
const human=document.getElementById('human'),st=document.getElementById('st'),
pr=document.getElementById('pr'),pv=document.getElementById('pv'),pd=document.getElementById('pd'),
logEl=document.getElementById('log'),
cv=document.getElementById('graph'),ctx=cv.getContext('2d');
// Router map par 7%,9% par hai. Room ~6m chaura mana hai:
// dot router se distance (m) ke circle par rehta hai.
const RX=7,RY=9,ROOM_M=6;
let hist=[],angle=0.7,x=50,y=48,tx=50,ty=48,lastSeq=-1,lastLogLen=0;
function frame(){
  x+=(tx-x)*0.12; y+=(ty-y)*0.12;
  human.style.left=x+'%'; human.style.top=y+'%';
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);
function renderLogs(logs){
  if(!logs||logs.length===lastLogLen)return;
  lastLogLen=logs.length;
  logEl.innerHTML=logs.slice().reverse().map(l=>{
    const c=l.msg.includes('Motion')?'m':l.msg.includes('Still')?'s':'';
    return '<div class="'+c+'"><b>'+l.time+'</b>'+l.msg+'</div>';
  }).join('');
}
async function poll(){
 try{
  const d=await (await fetch('/data')).json();
  document.getElementById('mode').textContent=
    (d.demo?'🎮 Demo mode · simulated signal':'📶 Live WiFi: '+(d.ssid||'?'))+' · by Kuldeep';
  renderLogs(d.logs);
  if(d.rssi===null){
    st.textContent='⚠️ No Signal';st.style.color='#ffaa00';
    pr.textContent=pv.textContent=pd.textContent='–';
    human.style.opacity=.25;return;
  }
  human.style.opacity=1;
  if(d.seq!==lastSeq){
    lastSeq=d.seq;
    const distM=d.distance||1;
    // distance -> map % (x), y aspect 4:3 ki wajah se scale adjust
    const radX=Math.min(88,distM/ROOM_M*100), radY=radX*0.75;
    angle+= d.motion ? 0.18 : 0.015;
    tx=RX+Math.cos(angle)*radX; ty=RY+Math.sin(angle)*radY;
    tx=Math.max(10,Math.min(90,tx)); ty=Math.max(12,Math.min(86,ty));
    hist.push(d.rssi); if(hist.length>145)hist.shift();
  }
  human.classList.toggle('motion',!!d.motion);
  st.textContent=d.motion?'🚨 Motion Detected':'✅ Still';
  st.style.color=d.motion?'#ff5555':'#00ffaa';
  pr.textContent=d.rssi+' dBm'; pv.textContent=d.variance;
  pd.textContent='~'+(d.distance||'–')+' m';
  ctx.clearRect(0,0,580,110);ctx.strokeStyle=d.motion?'#ff5555':'#00ffaa';
  ctx.lineWidth=2;ctx.beginPath();
  hist.forEach((v,i)=>{const X=i*4,Y=100-(v+95)*1.4;i?ctx.lineTo(X,Y):ctx.moveTo(X,Y)});
  ctx.stroke();ctx.fillStyle='#8b949e';ctx.font='11px sans-serif';
  ctx.fillText('RSSI (dBm)',8,14);
 }catch(e){st.textContent='⚠️ Server band hai';st.style.color='#ffaa00';}
}
setInterval(poll,250);poll();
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
    parser.add_argument("--threshold", type=float, default=1.0,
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
