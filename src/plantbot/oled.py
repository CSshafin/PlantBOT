"""
PlantBot OLED service (runs on the Raspberry Pi)

- Auto-rotates screens every AUTO_SECONDS on a 0.96" SSD1306 (128x64, I2C 0x3C)
- Dashboard can pick a screen: it is held for 10 s, then auto-rotation resumes
- HTTP API on port 5002 (separate from your camera server on 5001)

Install:  pip install luma.oled flask pillow
Enable I2C:  sudo raspi-config  ->  Interface Options  ->  I2C
Wiring: VCC 3.3V, GND, SDA GPIO2 (pin 3), SCL GPIO3 (pin 5)  (same bus as the BH1750)
Run:      python oled_service.py
"""
import os, json, math, time, socket, threading, textwrap, datetime
from flask import Flask, request, jsonify
from PIL import ImageFont
from luma.core.interface.serial import i2c
from luma.core.render import canvas
from luma.oled.device import ssd1306

# ---------------- settings ----------------
TELEMETRY_PATH = "/home/eng36/latest_telemetry.json"  # optional: only used if a JSON file exists on the Pi
STALE_SEC = 900                                       # older than this = sensors offline (match your sync interval)
AUTO_SECONDS = 5                                      # time per screen when auto-rotating
DEFAULT_HOLD = 10                                     # manual hold time if the dashboard sends none
PORT = 5002

# keep these equal to the dashboard thresholds
V_DRY, V_WET = 3.00, 1.20
SOIL_OPT = (40.0, 75.0)
TEMP_OPT = (18.0, 28.0)
HUM_OPT_MAX = 75.0
LUX_OPT_MIN = 1500.0
WD_V_DRY, WD_V_WET = 3.30, 1.00

ALL_SCREENS = ["overview", "status", "soil", "water", "disease", "sensors", "network", "clock"]
AUTO_ROTATION = ["overview", "status", "soil", "water", "disease", "sensors"]   # network + clock: manual only

# ---------------- display ----------------
device = ssd1306(i2c(port=1, address=0x3C), width=128, height=64)

def _font(size, bold=True):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    for base in ("/usr/share/fonts/truetype/dejavu/",):
        try:
            return ImageFont.truetype(base + name, size)
        except Exception:
            pass
    return ImageFont.load_default()

F_XL, F_L, F_M, F_S = _font(26), _font(15), _font(11), _font(9, bold=False)

def text_c(draw, y, s, font, x0=0, x1=128):
    w = draw.textlength(s, font=font)
    draw.text((x0 + (x1 - x0 - w) / 2, y), s, font=font, fill=255)

def header(draw, title):
    draw.text((2, 0), title, font=F_S, fill=255)
    draw.line((0, 11, 128, 11), fill=255)

def droplet(draw, cx, cy, r=7):
    draw.polygon([(cx, cy - r - 5), (cx - r + 1, cy), (cx + r - 1, cy)], fill=255)
    draw.ellipse((cx - r, cy - r + 3, cx + r, cy + r + 3), fill=255)

# ---------------- data ----------------
def _num(v):
    try:
        if v is None or isinstance(v, bool):
            return None
        f = float(v)
        return None if math.isnan(f) else f
    except Exception:
        return None

def _flag(v):
    if v is None:
        return None
    if isinstance(v, (bool, int, float)):
        return bool(v)
    s = str(v).strip().lower()
    if s in ("1", "true", "wet", "yes", "on", "detected"): return True
    if s in ("0", "false", "dry", "no", "off"): return False
    return None

def pct(v, dry, wet):
    if v is None: return None
    return max(0.0, min(100.0, (dry - v) / (dry - wet) * 100.0))

pushed = {"data": None, "recv": 0.0, "age": 0.0}   # readings pushed from the laptop

def read_data():
    d = {"temp": None, "hum": None, "lux": None, "soil": None, "wet": None, "wet_pct": None, "age": None}
    t, age = None, None
    if pushed["data"] is not None:                      # 1) readings pushed by push_telemetry.py
        a = pushed["age"] + (time.time() - pushed["recv"])
        if a <= STALE_SEC:
            t, age = pushed["data"], a
    if t is None:                                       # 2) fallback: JSON file on the Pi (if one exists)
        try:
            a = time.time() - os.path.getmtime(TELEMETRY_PATH)
            if a <= STALE_SEC:
                with open(TELEMETRY_PATH) as f:
                    t, age = json.load(f), a
        except Exception:
            pass
    d["age"] = age
    if t is None:
        return d
    d["temp"], d["hum"], d["lux"] = _num(t.get("temperature")), _num(t.get("humidity")), _num(t.get("light_lux"))
    d["soil"] = pct(_num(t.get("soil_voltage")), V_DRY, V_WET)
    d["wet"] = _flag(t.get("water_drop"))
    d["wet_pct"] = pct(_num(t.get("water_drop_voltage")), WD_V_DRY, WD_V_WET)
    if d["wet"] is None and d["wet_pct"] is not None:
        d["wet"] = d["wet_pct"] >= 20
    return d

disease = {"label": None, "conf": None}

def my_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "no network"

def plant_status(d):
    if all(d[k] is None for k in ("temp", "hum", "lux", "soil")):
        return "NO DATA", "Sensors offline"
    if d["soil"] is not None and d["soil"] < 25: return "WATER NOW", f"Soil {d['soil']:.0f}%"
    if d["soil"] is not None and d["soil"] < SOIL_OPT[0]: return "SOIL DRY", f"Soil {d['soil']:.0f}%"
    if d["soil"] is not None and d["soil"] > SOIL_OPT[1]: return "TOO WET", f"Soil {d['soil']:.0f}%"
    if d["hum"] is not None and d["temp"] is not None and d["hum"] > HUM_OPT_MAX and 16 <= d["temp"] <= 28:
        return "FUNGAL RISK", f"{d['hum']:.0f}% humidity"
    if d["temp"] is not None and d["temp"] > TEMP_OPT[1]: return "TOO HOT", f"{d['temp']:.1f} C"
    if d["temp"] is not None and d["temp"] < TEMP_OPT[0]: return "TOO COOL", f"{d['temp']:.1f} C"
    if d["lux"] is not None and d["lux"] < LUX_OPT_MIN: return "LOW LIGHT", f"{d['lux']:.0f} lux"
    return "ALL GOOD", "Plant is happy"

# ---------------- screens ----------------
def fmt(v, f="{:.1f}", unit=""):
    return "--" if v is None else f.format(v) + unit

def draw_screen(draw, name, d):
    if name == "overview":
        header(draw, "OVERVIEW")
        cells = [("TEMP", fmt(d["temp"], "{:.1f}", "C")), ("HUMIDITY", fmt(d["hum"], "{:.0f}", "%")),
                 ("LIGHT", fmt(d["lux"], "{:.0f}", "lx")), ("SOIL", fmt(d["soil"], "{:.0f}", "%"))]
        for i, (lab, val) in enumerate(cells):
            x, y = 2 + (i % 2) * 64, 15 + (i // 2) * 25
            draw.text((x, y), lab, font=F_S, fill=255)
            draw.text((x, y + 9), val, font=F_M, fill=255)

    elif name == "status":
        title, sub = plant_status(d)
        header(draw, "PLANT STATUS")
        text_c(draw, 20, title, F_L)
        text_c(draw, 44, sub, F_M)

    elif name == "soil":
        header(draw, "SOIL MOISTURE")
        if d["soil"] is None:
            text_c(draw, 26, "NO DATA", F_L)
        else:
            text_c(draw, 14, f"{d['soil']:.0f}%", F_XL)
            draw.rectangle((4, 48, 123, 58), outline=255)
            draw.rectangle((4, 48, 4 + int(119 * d["soil"] / 100), 58), fill=255)
            for p in SOIL_OPT:                       # optimal band ticks
                x = 4 + int(119 * p / 100)
                draw.line((x, 44, x, 47), fill=255)

    elif name == "water":
        header(draw, "WATER DROP")
        if d["wet"] is None:
            text_c(draw, 26, "NO DATA", F_L)
        else:
            if d["wet"]:
                droplet(draw, 28, 36)
            else:
                draw.ellipse((21, 29, 35, 43), outline=255)
            text_c(draw, 24, "WATER" if d["wet"] else "DRY", F_L, 44, 128)
            text_c(draw, 42, "detected" if d["wet"] else "no water", F_S, 44, 128)

    elif name == "disease":
        header(draw, "DISEASE CHECK")
        if not disease["label"]:
            text_c(draw, 26, "No image yet", F_M)
        else:
            lines = textwrap.wrap(disease["label"], 17)[:2]
            for i, ln in enumerate(lines):
                text_c(draw, 16 + i * 14, ln, F_M)
            text_c(draw, 46, f"{disease['conf']:.0f}% confidence", F_S)

    elif name == "sensors":
        header(draw, "SENSOR HEALTH")
        items = [("DHT22", d["temp"] is not None or d["hum"] is not None), ("LIGHT", d["lux"] is not None),
                 ("SOIL", d["soil"] is not None), ("WATER", d["wet"] is not None)]
        for i, (lab, ok) in enumerate(items):
            x, y = 2 + (i % 2) * 64, 18 + (i // 2) * 22
            draw.text((x, y), f"{lab} {'OK' if ok else '--'}", font=F_M, fill=255)

    elif name == "network":
        header(draw, "NETWORK")
        text_c(draw, 18, socket.gethostname() + ".local", F_M)
        text_c(draw, 38, my_ip(), F_M)

    elif name == "clock":
        now = datetime.datetime.now()
        header(draw, "CLOCK")
        text_c(draw, 15, now.strftime("%H:%M"), F_XL)
        text_c(draw, 47, now.strftime("%a %d %b %Y"), F_M)

# ---------------- state + HTTP API ----------------
lock = threading.Lock()
state = {"manual_screen": None, "manual_until": 0.0, "idx": 0, "last_switch": time.time(), "current": AUTO_ROTATION[0]}

app = Flask(__name__)

@app.post("/oled/show")
def api_show():
    body = request.get_json(silent=True) or {}
    screen = body.get("screen")
    if screen not in ALL_SCREENS:
        return jsonify(error="unknown screen", screens=ALL_SCREENS), 400
    secs = float(body.get("seconds", DEFAULT_HOLD))
    with lock:
        state["manual_screen"], state["manual_until"] = screen, time.time() + secs
    return jsonify(ok=True, screen=screen, seconds=secs)

@app.post("/oled/auto")
def api_auto():
    with lock:
        state["manual_until"] = 0.0
        state["last_switch"] = time.time()
    return jsonify(ok=True)

@app.post("/oled/telemetry")
def api_telemetry():
    b = request.get_json(silent=True) or {}
    t = b.get("telemetry")
    if not isinstance(t, dict):
        return jsonify(error="telemetry must be an object"), 400
    pushed["data"], pushed["recv"], pushed["age"] = t, time.time(), float(b.get("age", 0) or 0)
    return jsonify(ok=True)

@app.post("/oled/disease")
def api_disease():
    b = request.get_json(silent=True) or {}
    disease["label"], disease["conf"] = str(b.get("label", "")) or None, float(b.get("confidence", 0))
    return jsonify(ok=True)

@app.get("/oled/status")
def api_status():
    with lock:
        now = time.time()
        manual = state["manual_until"] > now
        return jsonify(mode="manual" if manual else "auto", screen=state["current"],
                       remaining=round(max(0.0, state["manual_until"] - now), 1),
                       auto_seconds=AUTO_SECONDS, screens=ALL_SCREENS, auto_rotation=AUTO_ROTATION)

def render_loop():
    while True:
        now = time.time()
        with lock:
            if state["manual_until"] > now:
                state["current"] = state["manual_screen"]
            else:
                if now - state["last_switch"] >= AUTO_SECONDS:
                    state["idx"] = (state["idx"] + 1) % len(AUTO_ROTATION)
                    state["last_switch"] = now
                elif state["current"] == state["manual_screen"] and state["manual_screen"]:
                    state["last_switch"] = now           # manual hold just ended: restart the 5 s timer
                    state["manual_screen"] = None
                state["current"] = AUTO_ROTATION[state["idx"]]
            screen = state["current"]
        d = read_data()
        with canvas(device) as draw:
            draw_screen(draw, screen, d)
        time.sleep(0.5)

if __name__ == "__main__":
    threading.Thread(target=lambda: app.run(host="0.0.0.0", port=PORT, threaded=True), daemon=True).start()
    render_loop()
