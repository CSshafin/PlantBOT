import os
import json
from flask import Flask, request, jsonify

app = Flask(__name__)

# Destination folder on Windows Desktop
DESKTOP_FOLDER = os.path.join(os.path.expanduser("~"), "Desktop", "PlantImages")
os.makedirs(DESKTOP_FOLDER, exist_ok=True)


@app.route("/upload", methods=["POST"])
def upload_file():
    if "image" not in request.files:
        return jsonify({"error": "No image attached"}), 400

    file = request.files["image"]
    if file.filename == "":
        return jsonify({"error": "Empty filename"}), 400

    # 1. Save incoming frame to Desktop/PlantImages
    save_path = os.path.join(DESKTOP_FOLDER, file.filename)
    file.save(save_path)

    # 2. Extract telemetry (including analog raindrop sensor fields)
    wd_raw = str(request.form.get("water_drop", "N/A")).strip().lower()
    water_drop_val = True if wd_raw == "true" else (False if wd_raw == "false" else "N/A")

    telemetry = {
        "temperature": request.form.get("temperature", "N/A"),
        "humidity": request.form.get("humidity", "N/A"),
        "light_lux": request.form.get("light_lux", "N/A"),
        "soil_voltage": request.form.get("soil_voltage", "N/A"),
        "soil_moisture": request.form.get("soil_moisture", "N/A"),
        "water_drop": water_drop_val,
        "water_drop_voltage": request.form.get("water_drop_voltage", "N/A"),
        "timestamp": request.form.get("timestamp", "")
    }

    # 3. Write companion JSON file read by dashboard.py and push_telemetry.py
    telemetry_path = os.path.join(DESKTOP_FOLDER, "latest_telemetry.json")
    with open(telemetry_path, "w") as f:
        json.dump(telemetry, f, indent=2)

    print(f"[SYNC SUCCESS] {file.filename} -> {save_path}")
    print(
        f"       DATA: T={telemetry['temperature']}°C | H={telemetry['humidity']}% | "
        f"Lux={telemetry['light_lux']} | Soil={telemetry['soil_moisture']}% | "
        f"Rain={telemetry['water_drop']} ({telemetry['water_drop_voltage']}V)"
    )

    return jsonify({"status": "received", "file": file.filename}), 200


if __name__ == "__main__":
    print(f"Receiver listening on port 5000... Destination: {DESKTOP_FOLDER}")
    app.run(host="0.0.0.0", port=5000)
