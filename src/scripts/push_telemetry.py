"""
Runs on your LAPTOP. Every few seconds it reads latest_telemetry.json
and sends it to the OLED service on the Pi, so the OLED shows live values.

Run:  python push_telemetry.py     (leave it open, Ctrl+C to stop)
"""
import os, json, time, requests

FILE = os.path.join(os.path.expanduser("~"), "Desktop", "PlantImages", "latest_telemetry.json")
PI_URL = "http://10.207.36.108:5002/oled/telemetry"   # use eng36.local if that resolves on your laptop
EVERY = 5

last_msg = None
while True:
    try:
        age = time.time() - os.path.getmtime(FILE)
        with open(FILE) as f:
            data = json.load(f)
        r = requests.post(PI_URL, json={"telemetry": data, "age": age}, timeout=3)
        msg = f"sent OK (file is {age:.0f}s old)" if r.ok else f"Pi replied {r.status_code}"
    except FileNotFoundError:
        msg = f"telemetry file not found: {FILE}"
    except Exception as e:
        msg = f"error: {e}"
    if msg != last_msg:
        print(time.strftime("%H:%M:%S"), msg)
        last_msg = msg
    time.sleep(EVERY)
