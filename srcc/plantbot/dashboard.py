import os
import glob
import time
import json
import math
import socket
import datetime
import requests
import numpy as np
import cv2
from PIL import Image
import streamlit as st

from app import load_model_and_cam, run_full_diagnosis, get_remedy

st.set_page_config(page_title="PlantBot", layout="wide", initial_sidebar_state="collapsed")

# If your Streamlit warns about use_container_width, use {"width": "stretch"}
STRETCH = {"use_container_width": True}

C_OK, C_WARN, C_BAD = "#6fcf97", "#f2c94c", "#eb5757"
C_TEXT, C_MUTED, C_INFO = "#eef1f3", "#a9b4bd", "#56b6e0"

# ---------------------------------------------------------
# Styles
# ---------------------------------------------------------
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@600;700&family=DM+Sans:wght@400;500;600;700&display=swap');

    :root {
        --bg-0: #12161a; --bg-1: #12161a; --bg-2: #161b20;
        --panel: #1c2227;
        --line: rgba(255, 255, 255, 0.10);
        --accent: #6fcf97; --text: #eef1f3; --muted: #a9b4bd;
    }
    html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
    #MainMenu, header, footer { visibility: hidden; }
    .block-container { padding-top: 1.4rem !important; padding-bottom: 2.5rem !important; max-width: 1400px; }

    .stApp { background: linear-gradient(160deg, var(--bg-2) 0%, var(--bg-1) 45%, var(--bg-0) 100%); background-attachment: fixed; color: var(--text); }
    .stApp, .stApp p, .stApp label, .stApp span, .stApp li { color: var(--text); }
    .stApp [data-testid="stCaptionContainer"], .stApp small { color: var(--muted) !important; }

    h1, h2, h3, h4, h5 { font-family: 'Cormorant Garamond', serif !important; font-weight: 600 !important; color: var(--text) !important; }
    h3 { font-size: 2rem !important; margin-bottom: 0 !important; }
    h4 { font-size: 1.4rem !important; }
    h5 { font-size: 1.15rem !important; color: var(--muted) !important; }

    .brand-header {
        background: var(--panel); border: 1px solid var(--line); border-radius: 20px;
        padding: 16px 26px; margin-bottom: 16px;
        display: flex; justify-content: space-between; align-items: center;
    }
    .brand-title { font-family: 'Cormorant Garamond', serif; font-size: 34px; font-weight: 700; line-height: 1; }
    .brand-sub { font-size: 13px; color: var(--muted); margin-top: 6px; }

    .chip { display: inline-flex; align-items: center; gap: 7px; padding: 3px 11px; border-radius: 999px; font-size: 12px; font-weight: 600; white-space: nowrap; border: 1px solid transparent; }
    .chip::before { content: ""; width: 7px; height: 7px; border-radius: 50%; background: currentColor; }
    .chip-ok     { color: #6fcf97; background: rgba(111,207,151,0.14); border-color: rgba(111,207,151,0.5); }
    .chip-warn   { color: #f2c94c; background: rgba(242,201,76,0.13); border-color: rgba(242,201,76,0.5); }
    .chip-bad    { color: #f08080; background: rgba(235,87,87,0.15); border-color: rgba(235,87,87,0.55); }
    .chip-off    { color: #8b98a3; background: rgba(255,255,255,0.06); border-color: rgba(255,255,255,0.18); }
    .chip-manual { color: #56b6e0; background: rgba(86,182,224,0.13); border-color: rgba(86,182,224,0.5); }

    .glass-card, .tile { background: var(--panel); border: 1px solid var(--line); border-radius: 18px; padding: 18px 20px; margin-bottom: 14px; }
    .tile { min-height: 196px; }
    .h200 { min-height: 200px; }
    .tile-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
    .tile-title, .card-title { font-size: 14px; font-weight: 600; color: var(--muted); }
    .card-title { margin-bottom: 6px; }
    .tile-value { font-family: 'Cormorant Garamond', serif; font-size: 44px; font-weight: 700; line-height: 1.05; margin: 8px 0 10px 0; }
    .tile-value .unit { font-size: 20px; font-weight: 600; color: var(--accent); margin-left: 3px; }
    .tile-value.nodata { font-family: 'DM Sans', sans-serif; font-size: 18px; font-weight: 600; color: #8b98a3; line-height: 44px; }
    .tile-note { font-size: 12px; color: var(--muted); margin-top: 8px; }
    .card-big { font-family: 'Cormorant Garamond', serif; font-size: 44px; font-weight: 700; line-height: 1.05; }
    .card-sub { font-size: 12.5px; color: var(--muted); line-height: 1.55; }

    .bar { position: relative; height: 8px; border-radius: 999px; background: rgba(255,255,255,0.12); }
    .bar-band { position: absolute; top: 0; height: 100%; border-radius: 999px; background: rgba(111,207,151,0.45); }
    .bar-pin { position: absolute; top: -5px; width: 5px; height: 18px; border-radius: 3px; transform: translateX(-50%); border: 2px solid #12161a; }
    .bar-ends { display: flex; justify-content: space-between; font-size: 11.5px; color: var(--muted); margin-top: 7px; }

    .issue { display: flex; gap: 10px; align-items: flex-start; padding: 8px 0; border-bottom: 1px solid rgba(255,255,255,0.08); font-size: 14px; }
    .issue:last-child { border-bottom: none; }
    .issue .dot { width: 9px; height: 9px; border-radius: 50%; margin-top: 6px; flex-shrink: 0; }

    .preview { margin: -6px 0 14px 0; }
    .preview .bar { margin-top: 6px; }
    .preview-row { display: flex; justify-content: space-between; align-items: center; font-size: 11.5px; color: var(--muted); }

    .sev-badge { display: inline-block; padding: 6px 14px; border-radius: 10px; font-weight: 600; font-size: 13.5px; }
    .sev-low  { background: rgba(111,207,151,0.16); color: #6fcf97; border: 1px solid rgba(111,207,151,0.6); }
    .sev-mod  { background: rgba(242,201,76,0.14); color: #f2c94c; border: 1px solid rgba(242,201,76,0.6); }
    .sev-high { background: rgba(224,163,110,0.16); color: #e0a36e; border: 1px solid rgba(224,163,110,0.6); }
    .sev-crit { background: rgba(235,87,87,0.18); color: #f08080; border: 1px solid rgba(235,87,87,0.7); }

    .remedy-panel { background: var(--panel); border: 1px solid var(--line); border-left: 4px solid var(--accent); border-radius: 16px; padding: 22px 26px; }
    .remedy-heading { font-family: 'Cormorant Garamond', serif; font-size: 24px; font-weight: 700; color: var(--accent); margin-bottom: 8px; }
    .remedy-paragraph { font-size: 14.5px; line-height: 1.8; color: #dfe5ea; }

    [data-testid="stVerticalBlockBorderWrapper"] { background: var(--panel); border: 1px solid var(--line) !important; border-radius: 18px !important; padding: 6px 10px; }
    [data-testid="stVerticalBlockBorderWrapper"] .tile { background: rgba(255,255,255,0.05); }
    [data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlockBorderWrapper"] { background: rgba(255,255,255,0.03); }

    div.stButton > button { border-radius: 999px; font-weight: 600; height: 46px; border: 1px solid var(--line); }
    button[kind="secondary"], button[data-testid="stBaseButton-secondary"] { background: var(--panel) !important; color: var(--text) !important; }
    button[kind="primary"], button[data-testid="stBaseButton-primary"] { background: #6fcf97 !important; color: #0c1a12 !important; border: none !important; }
    button[kind="primary"] p, button[data-testid="stBaseButton-primary"] p { color: #0c1a12 !important; }

    [data-testid="stMetric"] { background: rgba(255,255,255,0.05); border: 1px solid var(--line); border-radius: 14px; padding: 12px 14px; }
    [data-testid="stMetricLabel"] p { color: var(--muted) !important; font-size: 12.5px; }
    [data-testid="stMetricValue"] { font-family: 'Cormorant Garamond', serif; font-weight: 700; }
    [data-testid="stAlert"] { background: rgba(255,255,255,0.05) !important; border: 1px solid var(--line); border-radius: 14px; }
    [data-testid="stExpander"] { border: 1px solid var(--line) !important; border-radius: 14px !important; }
    [data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="base-input"] { background: #0e1215 !important; border-radius: 12px !important; border-color: var(--line) !important; }
    [data-testid="stNumberInput"] button { background: rgba(255,255,255,0.06) !important; color: var(--text) !important; border-color: var(--line) !important; }
    input, textarea, [data-baseweb="input"] input, [data-baseweb="base-input"] input, [data-testid="stNumberInputField"] {
        color: #eef1f3 !important; -webkit-text-fill-color: #eef1f3 !important; caret-color: #6fcf97 !important;
        background: transparent !important; opacity: 1 !important;
    }
    [data-baseweb="select"] div, [data-baseweb="select"] span { color: #eef1f3 !important; }
    [data-testid="stWidgetLabel"] p { color: var(--muted) !important; font-size: 13px; }
    div[data-testid="stToggle"] { padding-top: 10px; }
    button[data-baseweb="tab"] { color: var(--muted) !important; font-weight: 600; }
    button[data-baseweb="tab"][aria-selected="true"] { color: var(--accent) !important; }
    div[data-baseweb="tab-highlight"] { background-color: var(--accent) !important; }
    .stProgress > div > div > div > div { background: #6fcf97 !important; }
    .stProgress > div > div > div { background: rgba(255,255,255,0.10) !important; }
    hr { border-color: var(--line) !important; }
    code { background: rgba(255,255,255,0.08); color: var(--accent); border-radius: 6px; padding: 1px 6px; }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# Remedies
# ---------------------------------------------------------
DETAILED_REMEDIES = {
    "tomato late blight": (
        "Tomato Late Blight (Phytophthora infestans) is an aggressive, destructive oomycete that proliferates under cool, "
        "damp conditions. Immediately excise and incinerate all blighted foliage showing water-soaked olive or brown lesions—never "
        "compost infected tissue. Apply protectant fixed-copper fungicides or chlorothalonil across upper and lower canopy surfaces "
        "every 5 to 7 days. Convert strictly to ground-level drip irrigation, discontinue overhead watering, and thin overlapping stems "
        "to maintain relative humidity below 80%."
    ),
    "tomato early blight": (
        "Tomato Early Blight (Alternaria solani) presents characteristic dark brown concentric 'target-board' lesions surrounded by "
        "chlorotic rings on older bottom foliage. Prune affected leaves up to 30 cm from the soil line to eliminate primary inoculum. "
        "Apply copper octanoate, mancozeb, or potassium bicarbonate on a 7-to-10-day cycle. Spread clean straw or organic mulch across "
        "the soil surface to prevent spore splash-back during rain or watering."
    ),
    "tomato leaf mold": (
        "Tomato Leaf Mold (Passalora fulva) colonizes the abaxial (underside) leaf surface with pale olive sporulation when humidity "
        "exceeds 85%. Immediately improve ventilation, trim dense interior vegetative growth to promote light and air penetration, and "
        "apply biological sprays containing Bacillus subtilis or copper protectants. Ensure watering occurs only in early morning."
    ),
    "tomato septoria leaf spot": (
        "Septoria Leaf Spot (Septoria lycopersici) causes numerous circular necrotic spots with dark borders and tan centers dotted "
        "with fruiting pycnidia. Remove symptomatic foliage immediately upon detection. Spray copper hydroxide or neem oil every 7 days. "
        "Disinfect all pruning tools with a 10% bleach solution between cuts and mulch the root bed to halt soil splash transmission."
    ),
    "tomato spider mites": (
        "Two-Spotted Spider Mite (Tetranychus urticae) infestations trigger yellow foliar stippling and fine webbing under hot, dry "
        "microclimates. Spray the undersides of leaves thoroughly with insecticidal soap or 1.5% cold-pressed neem oil to suffocate "
        "nymphs and adults. Elevate localized relative humidity above 60% and release predatory mites (Phytoseiulus persimilis) for biological suppression."
    ),
    "tomato yellow leaf curl virus": (
        "Tomato Yellow Leaf Curl Virus (TYLCV) is a destructive Begomovirus vectored by silverleaf whiteflies (Bemisia tabaci). "
        "Because established systemic infections cannot be cured chemically, infected plants must be bagged and removed to protect neighbors. "
        "Deploy yellow sticky traps around the perimeter, apply neem or pyrethrin sprays to manage whitefly populations, and use reflective silver mulches."
    ),
    "tomato mosaic virus": (
        "Tomato Mosaic Virus (ToMV) causes mottled chlorotic foliage, curled leaves, and stunted development. No curative chemical agent exists; "
        "infected specimens must be culled. Wash hands thoroughly and sanitize all metal shears in a 10% household bleach or TSP solution "
        "for 10 minutes, as the virion spreads mechanically through contact."
    ),
    "potato early blight": (
        "Potato Early Blight (Alternaria solani) forms dark, zonate ringed spots bounded by leaf veins. Prune lower diseased foliage and "
        "apply protective copper or chlorothalonil fungicides every 7–10 days. Maintain balanced nitrogen and potassium fertilization to prevent vegetative stress."
    ),
    "potato late blight": (
        "Potato Late Blight (Phytophthora infestans) can destroy healthy canopies within days in damp, cool environments. Cut and bag infected stems "
        "immediately. Spray copper sulfate or systemic oomycete fungicides, hill soil deeply around the stems to protect developing tubers from washing spores, "
        "and reduce localized humidity."
    ),
    "apple scab": (
        "Apple Scab (Venturia inaequalis) produces olive-green to black velvety spots leading to leaf distortion and premature defoliation. "
        "Rake and destroy fallen leaves to eliminate overwintering spores. Apply preventive sulfur, captan, or copper sprays prior to rain events."
    )
}

def get_detailed_remedy(label_text: str):
    clean = label_text.lower().replace("___", " ").replace("_", " ").strip()
    if "healthy" in clean:
        return (
            "The diagnostic model and foliar color indices confirm that this plant exhibits healthy, vigorous vegetative tissue. "
            "Chloroplast pigmentation is uniform across the lamina with zero localized fungal sporulation, bacterial water-soaking, "
            "or viral mosaicism. Continue regular irrigation and maintain environmental parameters within the optimal green zone."
        )
    for key, text in DETAILED_REMEDIES.items():
        if key in clean or all(tok in clean for tok in key.split()):
            return text
    base_short = get_remedy(label_text)
    if base_short:
        return (
            f"{base_short} Additionally, isolate affected foliage immediately to prevent canopy spore transmission, "
            f"sterilize tools with 70% isopropyl alcohol, and avoid wetting leaf surfaces during late evening hours."
        )
    return (
        "Foliar physiological stress or early-stage pathological symptoms detected. Isolate the specimen, prune discolored tissue "
        "using sterilized shears, apply a broad-spectrum organic neem or copper-based protectant spray, and ensure soil moisture is balanced."
    )

# ---------------------------------------------------------
# Config and session state
# ---------------------------------------------------------
@st.cache_resource(show_spinner="Loading vision model...")
def get_cached_models():
    return load_model_and_cam()

processor, model, cam_engine = get_cached_models()

DESKTOP_DIR = os.path.join(os.path.expanduser("~"), "Desktop", "PlantImages")
os.makedirs(DESKTOP_DIR, exist_ok=True)
TELEMETRY_FILE = os.path.join(DESKTOP_DIR, "latest_telemetry.json")

PI_HOST, PI_PORT = "eng36.local", 5001
PI_TRIGGER_URL = f"http://{PI_HOST}:{PI_PORT}/trigger-capture"
PI_VIDEO_STREAM_URL = f"http://{PI_HOST}:{PI_PORT}/video_feed"
PI_LED_URL = f"http://{PI_HOST}:{PI_PORT}/led/control"
OLED_URL = f"http://{PI_HOST}:5002"
OLED_HOLD_SEC = 10
OLED_SCREENS = [
    ("overview", "Overview"), ("status", "Plant status"), ("soil", "Soil moisture"), ("water", "Water drop"),
    ("disease", "Disease result"), ("sensors", "Sensor health"), ("network", "Network"), ("clock", "Clock"),
]

MV_DEFAULTS = {
    "mv_temp": 25.5, "mv_hum": 62.0, "mv_lux": 3200.0,
    "mv_soil_unit": "Raw Voltage (V)", "mv_soil_v": 1.90, "mv_soil_pct": 61.0,
    "mv_water": False,
}
TH_DEFAULTS = {
    "temp_ext_min": -10.0, "temp_opt_min": 18.0, "temp_opt_max": 28.0, "temp_ext_max": 50.0,
    "hum_ext_min": 0.0, "hum_opt_min": 45.0, "hum_opt_max": 75.0, "hum_ext_max": 100.0,
    "lux_ext_min": 0.0, "lux_opt_min": 1500.0, "lux_opt_max": 12000.0, "lux_ext_max": 25000.0,
    "soil_v_dry": 3.00, "soil_v_wet": 1.20, "soil_opt_min": 40.0, "soil_opt_max": 75.0,
    "wd_v_dry": 3.30, "wd_v_wet": 1.00, "stale_sec": 180.0,
}
STATE_DEFAULTS = {
    **MV_DEFAULTS,
    **{f"th_{k}": v for k, v in TH_DEFAULTS.items()},
    "manual_override": False, "active_tab": "Home",
    "led_mode": "Auto (outdoor lux)", "led_brightness": 60, "saved_files": {},
}
# Re-assigning each run keeps widget values when their widget is not drawn (e.g. on another tab)
for _k, _v in STATE_DEFAULTS.items():
    st.session_state[_k] = st.session_state.get(_k, _v)

# ---------------------------------------------------------
# Helpers
# ---------------------------------------------------------
def _num(v):
    if v is None or isinstance(v, bool):
        return None
    try:
        f = float(v)
    except (ValueError, TypeError):
        return None
    return None if math.isnan(f) else f

def _flag(v):
    if v is None:
        return None
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return None if (isinstance(v, float) and math.isnan(v)) else bool(v)
    s = str(v).strip().lower()
    if s in ("1", "true", "wet", "yes", "on", "water", "detected"):
        return True
    if s in ("0", "false", "dry", "no", "off", "none"):
        return False
    return None

def read_telemetry_file():
    """(data, age in seconds), or (None, None) when missing or unreadable."""
    if not os.path.exists(TELEMETRY_FILE):
        return None, None
    try:
        with open(TELEMETRY_FILE, "r") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return None, None
        return data, max(0.0, time.time() - os.path.getmtime(TELEMETRY_FILE))
    except Exception:
        return None, None

@st.cache_data(ttl=15, show_spinner=False)
def pi_is_online(host, port):
    try:
        with socket.create_connection((host, port), timeout=0.8):
            return True
    except Exception:
        return False

@st.cache_data(ttl=2, show_spinner=False)
def oled_status(url):
    try:
        r = requests.get(f"{url}/oled/status", timeout=0.8)
        return r.json() if r.ok else None
    except Exception:
        return None

def oled_post(path, payload=None):
    try:
        return requests.post(f"{OLED_URL}{path}", json=payload or {}, timeout=1.5).ok
    except Exception:
        return False

def fetch_latest_image_path():
    files = []
    for ext in ("*.jpg", "*.jpeg", "*.png"):
        files.extend(glob.glob(os.path.join(DESKTOP_DIR, ext)))
    return max(files, key=os.path.getmtime) if files else None

def voltage_to_moisture_pct(v_measured, v_dry, v_wet):
    if abs(v_dry - v_wet) < 1e-5:
        return 0.0
    return float(max(0.0, min(100.0, ((v_dry - v_measured) / (v_dry - v_wet)) * 100.0)))

def moisture_pct_to_voltage(pct, v_dry, v_wet):
    return float(v_dry - (pct / 100.0) * (v_dry - v_wet))

def ago(sec):
    if sec is None:
        return "never"
    sec = int(sec)
    if sec < 60:
        return f"{sec}s ago"
    if sec < 3600:
        return f"{sec // 60} min ago"
    return f"{sec // 3600} h ago"

def fmt(v, d=1):
    return "—" if v is None else f"{v:.{d}f}"

def chip(label, cls):
    return f'<span class="chip chip-{cls}">{label}</span>'

def range_status(v, ext_min, opt_min, opt_max, ext_max):
    if v <= ext_min or v >= ext_max:
        return "bad", "Out of range", C_BAD
    if v < opt_min:
        return "warn", "Low", C_WARN
    if v > opt_max:
        return "warn", "High", C_WARN
    return "ok", "Optimal", C_OK

def bar_html(value, ext_min, opt_min, opt_max, ext_max):
    span = ext_max - ext_min if ext_max != ext_min else 1.0
    a = max(0.0, min(100.0, (opt_min - ext_min) / span * 100.0))
    b = max(a, min(100.0, (opt_max - ext_min) / span * 100.0))
    pin = ""
    if value is not None:
        rel = max(0.0, min(100.0, (value - ext_min) / span * 100.0))
        pin = f'<div class="bar-pin" style="left:{rel:.1f}%; background:{range_status(value, ext_min, opt_min, opt_max, ext_max)[2]};"></div>'
    return f'<div class="bar"><div class="bar-band" style="left:{a:.1f}%; width:{b-a:.1f}%;"></div>{pin}</div>'

def render_preview(value, ext_min, opt_min, opt_max, ext_max, unit=""):
    cls, label, _ = range_status(value, ext_min, opt_min, opt_max, ext_max)
    st.markdown(f"""
    <div class="preview">
        <div class="preview-row">{chip(label, cls)}<span>optimal {opt_min:g}–{opt_max:g}{unit}</span></div>
        {bar_html(value, ext_min, opt_min, opt_max, ext_max)}
    </div>""", unsafe_allow_html=True)

def generate_chlorophyll_map(img_pil):
    """Chlorophyll density map via ExG (2g - r - b)."""
    resized = cv2.resize(np.array(img_pil), (224, 224))
    hsv = cv2.cvtColor(resized, cv2.COLOR_RGB2HSV)
    green_mask = cv2.inRange(hsv, np.array([22, 35, 35]), np.array([90, 255, 255]))
    f = resized.astype(np.float32) / 255.0
    s = f[:, :, 0] + f[:, :, 1] + f[:, :, 2] + 1e-6
    exg = 2.0 * (f[:, :, 1] / s) - f[:, :, 0] / s - f[:, :, 2] / s
    chl = np.uint8(255 * np.clip((exg + 0.15) / 0.75, 0.0, 1.0))
    colored = cv2.cvtColor(cv2.applyColorMap(chl, cv2.COLORMAP_VIRIDIS), cv2.COLOR_BGR2RGB)
    bg = (green_mask > 0)[:, :, None]
    return np.where(bg, colored, (resized * 0.25 + colored * 0.35).astype(np.uint8))

def render_gauge_tile(title, value, unit, ext_min, opt_min, opt_max, ext_max,
                      note="", manual=False, decimals=1, empty_text="No sensor data"):
    if value is None:
        status = chip("Offline", "off")
        value_html = f'<div class="tile-value nodata">{empty_text}</div>'
    else:
        cls, label, _ = range_status(value, ext_min, opt_min, opt_max, ext_max)
        status = chip(f"Manual · {label}", "manual") if manual else chip(label, cls)
        value_html = f'<div class="tile-value">{value:.{decimals}f}<span class="unit">{unit}</span></div>'
    st.markdown(f"""
    <div class="tile">
        <div class="tile-head"><span class="tile-title">{title}</span>{status}</div>
        {value_html}
        {bar_html(value, ext_min, opt_min, opt_max, ext_max)}
        <div class="bar-ends"><span>{ext_min:g}</span><span>optimal {opt_min:g}–{opt_max:g}{unit.strip()}</span><span>{ext_max:g}</span></div>
        <div class="tile-note">{note}</div>
    </div>""", unsafe_allow_html=True)

def render_water_tile(wet, wetness_pct, manual=False, note=""):
    if wet is None and wetness_pct is None:
        status = chip("Offline", "off")
        value_html = '<div class="tile-value nodata">No sensor data</div>'
        bar = '<div class="bar"></div>'
    else:
        if wet is None:
            wet = (wetness_pct or 0) >= 20.0
        status = chip("Manual", "manual") if manual else (chip("Water detected", "warn") if wet else chip("Dry", "ok"))
        value_html = f'<div class="tile-value" style="font-size:36px;">{"Water detected" if wet else "Dry"}</div>'
        if wetness_pct is not None:
            bar = (f'<div class="bar"><div class="bar-band" style="left:0; width:{wetness_pct:.1f}%;"></div></div>'
                   f'<div class="bar-ends"><span>Surface wetness</span><span>{wetness_pct:.0f}%</span></div>')
        else:
            bar = '<div class="bar"></div><div class="bar-ends"><span>Digital output only</span><span></span></div>'
    st.markdown(f"""
    <div class="tile">
        <div class="tile-head"><span class="tile-title">Water drop sensor</span>{status}</div>
        {value_html}{bar}
        <div class="tile-note">{note}</div>
    </div>""", unsafe_allow_html=True)

def render_live_player(stream_url):
    st.markdown(f"""
    <div style="border-radius:16px; overflow:hidden; border:1px solid rgba(255,255,255,0.10); background:#0c0f12;">
        <img src="{stream_url}" style="width:100%; height:auto; display:block; min-height:270px; object-fit:cover;" alt="Waiting for stream at {stream_url}" />
    </div>""", unsafe_allow_html=True)

def mode_note(manual_on):
    if manual_on:
        st.markdown(chip("Manual mode: typed values replace live sensors", "manual"), unsafe_allow_html=True)
    else:
        st.markdown(chip("Live telemetry", "off"), unsafe_allow_html=True)
    st.write("")

def save_file_once(file_obj, prefix, name):
    """Write an uploaded file once; returns True only when a new file was saved."""
    fid = getattr(file_obj, "file_id", None) or f"{name}:{file_obj.size}"
    saved = st.session_state.saved_files
    if fid in saved and os.path.exists(saved[fid]):
        return False
    dest = os.path.join(DESKTOP_DIR, f"{prefix}_{int(time.time())}_{os.path.basename(name)}")
    with open(dest, "wb") as f:
        f.write(file_obj.getbuffer())
    saved[fid] = dest
    return True

def _auto_manual():
    st.session_state.manual_override = True

def _reset_manual():
    for k, v in MV_DEFAULTS.items():
        st.session_state[k] = v

def th_input(label, name, lo, hi, step):
    return st.number_input(label, float(lo), float(hi), step=float(step), key=f"th_{name}")

@st.cache_data(show_spinner="Analysing leaf image...", max_entries=8)
def cached_diagnosis(path, mtime, _proc, _model, _cam):
    with Image.open(path) as im:
        return run_full_diagnosis(im.convert("RGB"), _proc, _model, _cam)

# ---------------------------------------------------------
# Resolve values
# ---------------------------------------------------------
ss = st.session_state
th = {k: float(ss[f"th_{k}"]) for k in TH_DEFAULTS}
manual_on = bool(ss.manual_override)

tele, tele_age = read_telemetry_file()
tele_fresh = tele is not None and tele_age is not None and tele_age <= th["stale_sec"]
raw = tele if tele_fresh else {}

hw_temp = _num(raw.get("temperature"))
hw_hum = _num(raw.get("humidity"))
hw_lux = _num(raw.get("light_lux"))
hw_soil_v = _num(raw.get("soil_voltage"))
hw_water = _flag(raw.get("water_drop"))
hw_water_v = _num(raw.get("water_drop_voltage"))

online = {
    "dht": hw_temp is not None or hw_hum is not None,
    "bh": hw_lux is not None,
    "soil": hw_soil_v is not None,
    "water": hw_water is not None or hw_water_v is not None,
    "cam": pi_is_online(PI_HOST, PI_PORT),
}
online_count = sum(online.values())
hw_any = online["dht"] or online["bh"] or online["soil"] or online["water"]

if manual_on:
    cur_temp, cur_hum, cur_lux = float(ss.mv_temp), float(ss.mv_hum), float(ss.mv_lux)
    if ss.mv_soil_unit == "Raw Voltage (V)":
        cur_soil_v = float(ss.mv_soil_v)
        cur_soil_pct = voltage_to_moisture_pct(cur_soil_v, th["soil_v_dry"], th["soil_v_wet"])
    else:
        cur_soil_pct = float(ss.mv_soil_pct)
        cur_soil_v = moisture_pct_to_voltage(cur_soil_pct, th["soil_v_dry"], th["soil_v_wet"])
    cur_water, cur_water_pct = bool(ss.mv_water), None
    source_label, source_cls = "Manual override", "manual"
else:
    cur_temp, cur_hum, cur_lux = hw_temp, hw_hum, hw_lux
    cur_soil_v = hw_soil_v
    cur_soil_pct = voltage_to_moisture_pct(cur_soil_v, th["soil_v_dry"], th["soil_v_wet"]) if cur_soil_v is not None else None
    cur_water = hw_water
    cur_water_pct = voltage_to_moisture_pct(hw_water_v, th["wd_v_dry"], th["wd_v_wet"]) if hw_water_v is not None else None
    source_label, source_cls = ("Live telemetry", "ok") if hw_any else ("Sensors offline", "off")

latest_img_path = fetch_latest_image_path()
latest_img = None
diag_data = None
if latest_img_path:
    try:
        with Image.open(latest_img_path) as _im:
            latest_img = _im.convert("RGB")
        try:
            diag_data = cached_diagnosis(latest_img_path, os.path.getmtime(latest_img_path), processor, model, cam_engine)
        except Exception:
            diag_data = run_full_diagnosis(latest_img, processor, model, cam_engine)
    except Exception as ex:
        st.warning(f"Could not read the latest image: {ex}")
        latest_img, diag_data = None, None

if diag_data is not None:
    cur_green_pct = diag_data["green_pct"]
    cur_exg = diag_data["avg_exg"]
    top_disease = diag_data["predictions"][0]
else:
    cur_green_pct = cur_exg = None
    top_disease = {"label": "Awaiting leaf capture", "confidence": 0.0, "score": 0.0}

oled_state = oled_status(OLED_URL)
if diag_data is not None and oled_state is not None:
    _key = (latest_img_path, os.path.getmtime(latest_img_path))
    if ss.get("oled_pushed") != _key:
        if oled_post("/oled/disease", {
            "label": top_disease["label"].replace("___", " ").replace("_", " "),
            "confidence": top_disease["confidence"],
        }):
            ss["oled_pushed"] = _key

# ---------------------------------------------------------
# Header and navigation
# ---------------------------------------------------------
st.markdown(f"""
<div class="brand-header">
    <div>
        <div class="brand-title">PlantBot</div>
        <div class="brand-sub">Plant diagnostics and environment monitoring · Team 36 · Raspberry Pi 3A+</div>
    </div>
    <div>{chip(source_label, source_cls)}</div>
</div>
""", unsafe_allow_html=True)

nav_items = [("Home", "Home"), ("Sensors", "Sensors"), ("Disease", "Disease detection"), ("Manual", "Manual & thresholds")]
nav_cols = st.columns([1, 1, 1, 1, 0.9])
for col, (key, label) in zip(nav_cols[:4], nav_items):
    with col:
        if st.button(label, key=f"nav_{key}", type="primary" if ss.active_tab == key else "secondary", **STRETCH):
            ss.active_tab = key
            st.rerun()
with nav_cols[4]:
    st.toggle("Manual mode", key="manual_override")

st.write("")

# =========================================================
# HOME
# =========================================================
if ss.active_tab == "Home":
    now_dt = datetime.datetime.now()

    score = 100
    used = 0
    issues = []

    if cur_temp is not None:
        used += 1
        if cur_temp <= th["temp_ext_min"] or cur_temp >= th["temp_ext_max"]:
            score -= 40; issues.append(("bad", f"Extreme temperature ({cur_temp:.1f}°C) is outside the survivable range"))
        elif cur_temp < th["temp_opt_min"]:
            score -= 15; issues.append(("warn", f"Cool air ({cur_temp:.1f}°C) slows growth"))
        elif cur_temp > th["temp_opt_max"]:
            score -= 18; issues.append(("warn", f"Heat stress ({cur_temp:.1f}°C) increases water loss"))

    if cur_hum is not None:
        used += 1
        if cur_hum > th["hum_opt_max"] and cur_temp is not None and 16.0 <= cur_temp <= 28.0:
            score -= 22; issues.append(("bad", f"High fungal risk: {cur_hum:.0f}% humidity at {cur_temp:.1f}°C favors spores"))
        elif cur_hum < th["hum_opt_min"]:
            score -= 12; issues.append(("warn", f"Dry air ({cur_hum:.0f}% RH)"))

    if cur_soil_pct is not None:
        used += 1
        if cur_soil_pct < 25.0:
            score -= 30; issues.append(("bad", f"Soil is very dry ({cur_soil_pct:.1f}% / {cur_soil_v:.2f} V). Water now"))
        elif cur_soil_pct < th["soil_opt_min"]:
            score -= 15; issues.append(("warn", f"Soil moisture is below optimal ({cur_soil_pct:.1f}%)"))
        elif cur_soil_pct > th["soil_opt_max"]:
            score -= 15; issues.append(("warn", f"Soil is over-watered ({cur_soil_pct:.1f}%), roots may lack oxygen"))

    if cur_lux is not None:
        used += 1
        if cur_lux < th["lux_opt_min"]:
            score -= 10; issues.append(("warn", f"Low light ({cur_lux:.0f} lux)"))
        elif cur_lux > th["lux_opt_max"]:
            score -= 10; issues.append(("warn", f"Excess light ({cur_lux:.0f} lux)"))

    if cur_water is not None:
        used += 1
        if cur_water and cur_hum is not None and cur_hum > th["hum_opt_max"]:
            score -= 10; issues.append(("warn", "Water on the sensor with high humidity: prolonged leaf wetness favors fungal infection"))

    if diag_data is not None:
        used += 1
        if "healthy" not in top_disease["label"].lower() and top_disease["confidence"] > 50.0:
            score -= 25
            d_name = top_disease["label"].replace("___", " - ").replace("_", " ")
            issues.append(("bad", f"Disease symptoms detected: {d_name} ({top_disease['confidence']:.1f}%)"))
        if cur_exg is not None and cur_exg < 0.05:
            score -= 10; issues.append(("warn", f"Low chlorophyll vigor (ExG {cur_exg:.3f})"))

    score = max(5, min(100, score)) if used else None

    if score is None:
        h_color, h_badge, h_cls = C_MUTED, "No data", "off"
    elif score >= 82:
        h_color, h_badge, h_cls = C_OK, "Healthy", "ok"
    elif score >= 55:
        h_color, h_badge, h_cls = C_WARN, "Moderate stress", "warn"
    else:
        h_color, h_badge, h_cls = C_BAD, "Critical stress", "bad"

    if cur_hum is None or cur_lux is None or cur_temp is None:
        w_state = "Waiting for sensor data"
    elif cur_hum >= 80.0 and cur_lux < 2500:
        w_state = "Humid and overcast"
    elif cur_temp >= 32.0 and cur_lux >= 5000:
        w_state = "Hot with strong light"
    elif cur_lux < 600:
        w_state = "Night or very low light"
    else:
        w_state = "Mild and balanced"

    c_health, c_weath, c_date = st.columns([1.45, 1.15, 1])

    with c_health:
        score_html = (f'<span style="color:{h_color};">{score}</span><span style="font-size:22px; color:{C_MUTED}; font-weight:600;"> / 100</span>'
                      if score is not None else f'<span style="font-size:22px; color:{C_MUTED}; font-family:DM Sans,sans-serif; font-weight:600;">No data yet</span>')
        st.markdown(f"""
        <div class="glass-card h200">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <div class="card-title">Plant health</div>{chip(h_badge, h_cls)}
            </div>
            <div class="card-big" style="margin-top:6px;">{score_html}</div>
            <div style="background:rgba(255,255,255,0.12); border-radius:999px; height:8px; overflow:hidden; margin:12px 0;">
                <div style="background:{h_color}; width:{score or 0}%; height:100%; border-radius:999px;"></div>
            </div>
            <div class="card-sub">Based on {used} of 6 inputs: temperature, humidity, light, soil, water drop, leaf image</div>
        </div>""", unsafe_allow_html=True)

    with c_weath:
        src_chip = chip("Manual", "manual") if manual_on else ""
        st.markdown(f"""
        <div class="glass-card h200">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <div class="card-title">Conditions at the plant</div>{src_chip}
            </div>
            <div class="card-big" style="font-size:40px;">{fmt(cur_temp)}°C <span style="font-size:20px; color:{C_MUTED}; font-weight:600;">/ {fmt(cur_hum, 0)}% RH</span></div>
            <div style="font-size:15px; font-weight:600; color:{C_INFO}; margin-top:4px;">{w_state}</div>
            <div class="card-sub" style="margin-top:12px;">
                Light <strong style="color:{C_TEXT};">{fmt(cur_lux, 0)} lux</strong> &nbsp;·&nbsp;
                Soil <strong style="color:{C_TEXT};">{fmt(cur_soil_pct)}%</strong>
            </div>
        </div>""", unsafe_allow_html=True)

    with c_date:
        last_txt = "no telemetry file" if tele_age is None else ago(tele_age)
        st.markdown(f"""
        <div class="glass-card h200">
            <div class="card-title">Station</div>
            <div class="card-big" style="font-size:34px;">{now_dt.strftime("%I:%M %p")}</div>
            <div class="card-sub">{now_dt.strftime("%A, %d %B %Y")}</div>
            <div class="card-sub" style="margin-top:12px;">
                Sensors online <strong style="color:{C_TEXT};">{online_count} of 5</strong><br>
                Last reading <strong style="color:{C_TEXT};">{last_txt}</strong>
            </div>
        </div>""", unsafe_allow_html=True)

    b_left, b_right = st.columns([1.35, 1])

    with b_left:
        with st.container(border=True):
            st.markdown("#### What needs attention")
            if used == 0:
                st.info("No sensor data or leaf image yet.")
            elif not issues:
                st.success("All available readings are within their optimal ranges.")
            else:
                colors = {"bad": C_BAD, "warn": C_WARN}
                st.markdown("".join(
                    f'<div class="issue"><span class="dot" style="background:{colors[s]};"></span><span>{t}</span></div>'
                    for s, t in issues), unsafe_allow_html=True)

            st.markdown("---")
            m1, m2, m3, m4, m5 = st.columns(5)
            m1.metric("Green canopy", f"{cur_green_pct:.1f}%" if cur_green_pct is not None else "—")
            m2.metric("ExG vigor", f"{cur_exg:.3f}" if cur_exg is not None else "—")
            if cur_soil_pct is not None:
                m3.metric("Soil moisture", f"{cur_soil_pct:.1f}%", f"{cur_soil_v:.2f} V", delta_color="off")
            else:
                m3.metric("Soil moisture", "—")
            m4.metric("Water drop", "—" if cur_water is None else ("Wet" if cur_water else "Dry"))
            m5.metric("AI diagnosis", top_disease["label"].split("___")[-1].replace("_", " ")[:16])

    with b_right:
        with st.container(border=True):
            st.markdown("#### Camera")
            view_choice = st.radio("Display mode", ["Latest snapshot", "Live video"], horizontal=True, label_visibility="collapsed")
            if view_choice == "Live video":
                if online["cam"]:
                    render_live_player(PI_VIDEO_STREAM_URL)
                else:
                    st.info("Pi camera is offline.")
            elif latest_img is not None:
                mod_str = datetime.datetime.fromtimestamp(os.path.getmtime(latest_img_path)).strftime("%b %d, %I:%M:%S %p")
                st.image(latest_img, caption=f"{os.path.basename(latest_img_path)} · {mod_str}", **STRETCH)
            else:
                st.info("No saved images yet.")

# =========================================================
# SENSORS
# =========================================================
elif ss.active_tab == "Sensors":
    st.markdown("### Sensors")
    st.caption("Each reading is plotted between its extreme limits, with the optimal range shaded.")
    mode_note(manual_on)

    st.markdown("##### Air and light")
    s1, s2, s3 = st.columns(3)
    with s1:
        render_gauge_tile("Temperature · DHT22", cur_temp, "°C",
                          th["temp_ext_min"], th["temp_opt_min"], th["temp_opt_max"], th["temp_ext_max"],
                          note="GPIO 4 (pin 7)", manual=manual_on)
    with s2:
        render_gauge_tile("Humidity · DHT22", cur_hum, "%",
                          th["hum_ext_min"], th["hum_opt_min"], th["hum_opt_max"], th["hum_ext_max"],
                          note="Above 85% raises fungal risk", manual=manual_on)
    with s3:
        render_gauge_tile("Light · BH1750", cur_lux, " lux",
                          th["lux_ext_min"], th["lux_opt_min"], th["lux_opt_max"], th["lux_ext_max"],
                          note="I2C address 0x23", manual=manual_on, decimals=0)

    st.markdown("##### Soil and water")
    w1, w2, _ = st.columns(3)
    with w1:
        render_gauge_tile("Soil moisture · capacitive", cur_soil_pct, "%",
                          0.0, th["soil_opt_min"], th["soil_opt_max"], 100.0,
                          note=(f"{cur_soil_v:.2f} V · Vdry {th['soil_v_dry']:.2f}, Vwet {th['soil_v_wet']:.2f}"
                                if cur_soil_v is not None else f"Vdry {th['soil_v_dry']:.2f} V, Vwet {th['soil_v_wet']:.2f} V"),
                          manual=manual_on)
    with w2:
        render_water_tile(cur_water, cur_water_pct, manual=manual_on,
                          note="Digital output, plus analog wetness if connected")

    st.markdown("##### Leaf image")
    l1, l2, _ = st.columns(3)
    with l1:
        render_gauge_tile("Green canopy", cur_green_pct, "%", 0.0, 35.0, 95.0, 100.0,
                          note="Share of the image in the healthy green hue band", empty_text="No image")
    with l2:
        render_gauge_tile("Excess green index", cur_exg, "", -0.5, 0.10, 0.55, 1.0,
                          note="ExG = 2g − r − b", decimals=3, empty_text="No image")

# =========================================================
# DISEASE DETECTION
# =========================================================
elif ss.active_tab == "Disease":
    st.markdown("### Disease detection")

    if latest_img is None or diag_data is None:
        st.warning("No plant image available. Capture or upload one on the Manual & thresholds page.")
    else:
        raw_label = top_disease["label"]
        pretty_label = raw_label.replace("___", " — ").replace("_", " ")
        conf = top_disease["confidence"]

        if "healthy" in raw_label.lower():
            sev_title, sev_cls = "Level 0 · Healthy", "sev-low"
            sev_desc = "Leaf tissue looks intact with no visible lesions."
        elif ("late_blight" in raw_label.lower() or "virus" in raw_label.lower()) and (cur_green_pct < 40.0 or conf >= 80.0):
            sev_title, sev_cls = "Level 4 · Critical", "sev-crit"
            sev_desc = "Aggressive pathogen detected. High risk of complete leaf necrosis."
        elif conf >= 75.0 or cur_green_pct < 35.0:
            sev_title, sev_cls = "Level 3 · High", "sev-high"
            sev_desc = "Active lesions across the leaf. Treat promptly."
        else:
            sev_title, sev_cls = "Level 2 · Moderate", "sev-mod"
            sev_desc = "Early-stage spotting. Manageable with targeted care."

        d1, d2, d3 = st.columns([1.2, 0.9, 1.3])
        with d1:
            st.markdown(f"""
            <div class="glass-card">
                <div class="card-title">Predicted condition</div>
                <div class="card-big" style="font-size:30px; color:{C_OK};">{pretty_label}</div>
                <div class="card-sub" style="margin-top:6px;">MobileNetV2 fine-tuned on PlantVillage</div>
            </div>""", unsafe_allow_html=True)
        with d2:
            st.markdown(f"""
            <div class="glass-card">
                <div class="card-title">Confidence</div>
                <div class="card-big" style="color:{C_INFO};">{conf:.1f}%</div>
                <div class="card-sub" style="margin-top:6px;">Green tissue {cur_green_pct:.1f}% · ExG {cur_exg:.2f}</div>
            </div>""", unsafe_allow_html=True)
        with d3:
            st.markdown(f"""
            <div class="glass-card">
                <div class="card-title">Severity</div>
                <div style="margin: 8px 0;"><span class="sev-badge {sev_cls}">{sev_title}</span></div>
                <div class="card-sub">{sev_desc}</div>
            </div>""", unsafe_allow_html=True)

        with st.container(border=True):
            st.markdown("#### Image analysis")
            chl_map = generate_chlorophyll_map(latest_img)
            v1, v2, v3, v4 = st.columns(4)
            with v1:
                st.markdown("**Original frame**")
                st.image(diag_data["resized_orig"], caption="224×224 input", **STRETCH)
            with v2:
                st.markdown("**Green mask**")
                st.image(diag_data["mask"], caption=f"Green canopy {cur_green_pct:.1f}%", **STRETCH)
            with v3:
                st.markdown("**Chlorophyll map**")
                st.image(chl_map, caption="ExG density", **STRETCH)
            with v4:
                st.markdown("**Grad-CAM heatmap**")
                st.image(diag_data["overlay"], caption="Regions driving the prediction", **STRETCH)

        p_col, r_col = st.columns([1, 1.45])
        with p_col:
            with st.container(border=True):
                st.markdown("#### Top 3 predictions")
                for idx, p in enumerate(diag_data["predictions"], start=1):
                    clean_name = p["label"].replace("___", " : ").replace("_", " ")
                    st.write(f"**{idx}. {clean_name}** — `{p['confidence']:.1f}%`")
                    st.progress(float(min(1.0, max(0.0, p["score"]))))

        with r_col:
            st.markdown(f"""
            <div class="remedy-panel">
                <div class="remedy-heading">Treatment plan</div>
                <div style="font-size:12.5px; color:{C_MUTED}; margin-bottom:10px;">{pretty_label} &nbsp;·&nbsp; {sev_title}</div>
                <div class="remedy-paragraph">{get_detailed_remedy(raw_label)}</div>
            </div>""", unsafe_allow_html=True)

# =========================================================
# MANUAL & THRESHOLDS
# =========================================================
elif ss.active_tab == "Manual":
    st.markdown("### Manual input, thresholds and capture")
    mode_note(manual_on)

    # ---- Sensor status ----
    with st.container(border=True):
        top_l, top_r = st.columns([3, 1])
        with top_l:
            st.markdown("#### Sensor status")
            if tele is None:
                st.caption("No telemetry file found.")
            elif not tele_fresh:
                st.caption(f"Telemetry is stale (last update {ago(tele_age)}).")
            else:
                st.caption(f"Last telemetry update {ago(tele_age)}.")
        with top_r:
            st.number_input("Offline after (s)", 30.0, 3600.0, step=30.0, key="th_stale_sec")

        sensor_rows = [
            ("DHT22", "Temperature and humidity", online["dht"], "GPIO 4"),
            ("BH1750", "Light", online["bh"], "I2C 0x23"),
            ("Soil sensor", "Capacitive moisture", online["soil"], "ADC"),
            ("Water drop sensor", "Rain and leaf wetness", online["water"], "Digital / ADC"),
            ("Pi camera", "OV5647 image and video", online["cam"], f"{PI_HOST}:{PI_PORT}"),
        ]
        for col, (name, what, is_on, where) in zip(st.columns(5), sensor_rows):
            with col:
                st.markdown(f"""
                <div class="tile" style="min-height:120px; margin-bottom:8px;">
                    <div class="tile-title">{name}</div>
                    <div style="margin:8px 0;">{chip("Online", "ok") if is_on else chip("Offline", "off")}</div>
                    <div class="tile-note" style="margin-top:0;">{what}<br>{where if is_on else "No sensor data"}</div>
                </div>""", unsafe_allow_html=True)

    # ---- OLED ----
    with st.container(border=True):
        o_l, o_r = st.columns([3, 1])
        with o_l:
            st.markdown("#### OLED display")
        status_ph = o_r.empty()
        caption_ph = st.empty()

        acted = False
        cols = st.columns(4)
        for i, (key, label) in enumerate(OLED_SCREENS):
            with cols[i % 4]:
                if st.button(label, key=f"oled_{key}", disabled=oled_state is None, **STRETCH):
                    acted = oled_post("/oled/show", {"screen": key, "seconds": OLED_HOLD_SEC}) or acted
        if st.button("Resume auto-rotate", key="oled_auto", disabled=oled_state is None):
            acted = oled_post("/oled/auto") or acted

        if acted:
            oled_status.clear()
        live_oled = oled_status(OLED_URL)
        names = dict(OLED_SCREENS)
        if live_oled is None:
            status_ph.markdown(chip("Offline", "off"), unsafe_allow_html=True)
            caption_ph.caption("OLED service not reachable on the Pi (port 5002). Start oled_service.py there.")
        else:
            status_ph.markdown(chip("Online", "ok"), unsafe_allow_html=True)
            now_name = names.get(live_oled.get("screen"), live_oled.get("screen", "—"))
            if live_oled.get("mode") == "manual":
                caption_ph.caption(f"Showing {now_name} · auto-rotate resumes in {float(live_oled.get('remaining', 0)):.0f} s")
            else:
                caption_ph.caption(f"Auto-rotating every {live_oled.get('auto_seconds', '?')} s · now showing {now_name}")

    col_l, col_r = st.columns([1.1, 1])

    # ---- Left: manual values and limits ----
    with col_l:
        with st.container(border=True):
            hd_l, hd_r = st.columns([2, 1])
            with hd_l:
                st.markdown("#### Manual sensor values")
            with hd_r:
                st.button("Reset to defaults", key="mv_reset", on_click=_reset_manual, **STRETCH)

            m1, m2 = st.columns(2)
            with m1:
                st.number_input("Temperature (°C)", -40.0, 80.0, step=0.5, key="mv_temp", on_change=_auto_manual)
                render_preview(float(ss.mv_temp), th["temp_ext_min"], th["temp_opt_min"], th["temp_opt_max"], th["temp_ext_max"], "°C")
                st.number_input("Humidity (%)", 0.0, 100.0, step=1.0, key="mv_hum", on_change=_auto_manual)
                render_preview(float(ss.mv_hum), th["hum_ext_min"], th["hum_opt_min"], th["hum_opt_max"], th["hum_ext_max"], "%")
            with m2:
                st.number_input("Light (lux)", 0.0, 100000.0, step=100.0, key="mv_lux", on_change=_auto_manual)
                render_preview(float(ss.mv_lux), th["lux_ext_min"], th["lux_opt_min"], th["lux_opt_max"], th["lux_ext_max"], " lux")
                st.selectbox("Soil input unit", ["Raw Voltage (V)", "Volumetric Moisture (%)"], key="mv_soil_unit", on_change=_auto_manual)
                if ss.mv_soil_unit == "Raw Voltage (V)":
                    st.number_input("Soil sensor voltage (V)", 0.0, 5.0, step=0.05, key="mv_soil_v", on_change=_auto_manual)
                    prev_soil = voltage_to_moisture_pct(float(ss.mv_soil_v), th["soil_v_dry"], th["soil_v_wet"])
                    soil_eq = f"Equals {prev_soil:.1f}% moisture"
                else:
                    st.number_input("Soil moisture (%)", 0.0, 100.0, step=1.0, key="mv_soil_pct", on_change=_auto_manual)
                    prev_soil = float(ss.mv_soil_pct)
                    soil_eq = f"Equals {moisture_pct_to_voltage(prev_soil, th['soil_v_dry'], th['soil_v_wet']):.2f} V"
                render_preview(prev_soil, 0.0, th["soil_opt_min"], th["soil_opt_max"], 100.0, "%")
                st.caption(soil_eq)

            st.toggle("Water detected on sensor", key="mv_water", on_change=_auto_manual)

        with st.expander("Limits and calibration"):
            t_temp, t_hum, t_lux, t_soil = st.tabs(["Temperature", "Humidity", "Light", "Soil and water"])
            with t_temp:
                a, b = st.columns(2)
                with a:
                    th_input("Extreme low (°C)", "temp_ext_min", -50, 20, 1)
                    th_input("Optimal min (°C)", "temp_opt_min", -10, 35, 1)
                with b:
                    th_input("Extreme high (°C)", "temp_ext_max", 25, 80, 1)
                    th_input("Optimal max (°C)", "temp_opt_max", 15, 50, 1)
            with t_hum:
                a, b = st.columns(2)
                with a:
                    th_input("Extreme low (%)", "hum_ext_min", 0, 50, 1)
                    th_input("Optimal min (%)", "hum_opt_min", 0, 100, 1)
                with b:
                    th_input("Extreme high (%)", "hum_ext_max", 50, 100, 1)
                    th_input("Optimal max (%)", "hum_opt_max", 0, 100, 1)
            with t_lux:
                a, b = st.columns(2)
                with a:
                    th_input("Extreme low (lux)", "lux_ext_min", 0, 5000, 100)
                    th_input("Optimal min (lux)", "lux_opt_min", 0, 100000, 100)
                with b:
                    th_input("Extreme high (lux)", "lux_ext_max", 1000, 100000, 500)
                    th_input("Optimal max (lux)", "lux_opt_max", 0, 100000, 100)
            with t_soil:
                a, b = st.columns(2)
                with a:
                    th_input("Soil optimal min (%)", "soil_opt_min", 0, 100, 1)
                    th_input("Soil dry reference Vdry (V)", "soil_v_dry", 1.5, 5.0, 0.05)
                    th_input("Water drop dry reference (V)", "wd_v_dry", 1.5, 5.0, 0.05)
                with b:
                    th_input("Soil optimal max (%)", "soil_opt_max", 0, 100, 1)
                    th_input("Soil wet reference Vwet (V)", "soil_v_wet", 0.5, 2.8, 0.05)
                    th_input("Water drop wet reference (V)", "wd_v_wet", 0.0, 2.8, 0.05)

            def _ordered(*v):
                return all(v[i] <= v[i + 1] for i in range(len(v) - 1))
            checks = [
                (_ordered(ss.th_temp_ext_min, ss.th_temp_opt_min, ss.th_temp_opt_max, ss.th_temp_ext_max), "Temperature limits are out of order."),
                (_ordered(ss.th_hum_ext_min, ss.th_hum_opt_min, ss.th_hum_opt_max, ss.th_hum_ext_max), "Humidity limits are out of order."),
                (_ordered(ss.th_lux_ext_min, ss.th_lux_opt_min, ss.th_lux_opt_max, ss.th_lux_ext_max), "Light limits are out of order."),
                (ss.th_soil_opt_min <= ss.th_soil_opt_max, "Soil optimal min is above optimal max."),
                (ss.th_soil_v_dry > ss.th_soil_v_wet, "Soil Vdry must be higher than Vwet."),
                (ss.th_wd_v_dry > ss.th_wd_v_wet, "Water drop dry voltage must be higher than wet voltage."),
            ]
            for ok, msg in checks:
                if not ok:
                    st.warning(msg)

    # ---- Right: capture and LED ----
    with col_r:
        with st.container(border=True):
            st.markdown("#### Capture a leaf image")

            if st.toggle("Show live camera viewfinder", key="show_vf"):
                if online["cam"]:
                    render_live_player(PI_VIDEO_STREAM_URL)
                else:
                    st.info("Pi camera is offline.")

            if st.button("Capture from Pi camera", type="primary", disabled=not online["cam"], **STRETCH):
                with st.status(f"Contacting the Pi camera ({PI_HOST}:{PI_PORT})...", expanded=True) as status:
                    try:
                        res = requests.post(PI_TRIGGER_URL, timeout=12)
                        if res.status_code == 200:
                            st.write("Captured. Syncing to the PlantImages folder...")
                            time.sleep(1.8)
                            status.update(label="New leaf image received", state="complete")
                            st.rerun()
                        else:
                            status.update(label="Capture failed", state="error")
                            st.error(f"Error from Pi: {res.text}")
                    except Exception as ex:
                        status.update(label="Could not reach the Pi", state="error")
                        st.error(f"Could not reach {PI_TRIGGER_URL}: {ex}")
            if not online["cam"]:
                st.caption("Pi camera offline. Upload an image or use the webcam.")

            st.markdown("---")
            u_tab1, u_tab2 = st.tabs(["Upload image", "Webcam snapshot"])

            with u_tab1:
                uploaded = st.file_uploader("Leaf sample (JPG, JPEG, PNG)", type=["jpg", "jpeg", "png"])
                if uploaded is not None:
                    if save_file_once(uploaded, "manual", uploaded.name):
                        st.rerun()
                    st.success(f"`{uploaded.name}` is the active frame.")
                    st.image(uploaded, **STRETCH)

            with u_tab2:
                snap = st.camera_input("Take a webcam picture")
                if snap is not None:
                    if save_file_once(snap, "webcam", "snapshot.jpg"):
                        st.rerun()
                    st.success("Webcam picture is the active frame.")

        with st.container(border=True):
            st.markdown("#### LED brightness")
            is_manual = st.radio("Mode", ["Auto (outdoor lux)", "Manual"], horizontal=True, key="led_mode") == "Manual"
            st.slider("Brightness (%)", 0, 100, step=5, key="led_brightness", disabled=not is_manual)

            if st.button("Apply LED settings", key="apply_led_btn", type="primary", **STRETCH):
                payload = {"mode": "manual" if is_manual else "auto", "brightness": int(ss.led_brightness)}
                try:
                    resp = requests.post(PI_LED_URL, json=payload, timeout=4)
                    if resp.status_code == 200:
                        res = resp.json()
                        st.success(f"LED updated: {str(res.get('mode', payload['mode'])).upper()} ({res.get('brightness', payload['brightness'])}%)")
                    else:
                        st.error(f"Pi returned HTTP {resp.status_code}")
                except Exception as ex:
                    st.error(f"Could not reach Pi: {ex}")
