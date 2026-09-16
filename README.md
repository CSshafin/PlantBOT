# 🌱 PlantBOT — IoT Plant Health Monitoring System

A low-cost Raspberry Pi-based system that monitors plant health by combining 
image-based pixel analysis with environmental sensor data, displayed on a 
real-time dashboard with AI-powered disease detection.

## 📌 Overview

Manual plant monitoring is slow and often detects problems too late. PlantBOT 
automates this by continuously tracking plant conditions and flagging early 
signs of stress or disease — making precision agriculture accessible at a 
fraction of the cost.

## ✨ Features

- **Continuous Environmental Monitoring** — Temperature, humidity, light intensity, soil moisture
- **Automated Image-Based Health Assessment** — No manual inspection needed
- **AI Disease Detection** — Automatic checks with a manual trigger option
- **Real-Time Dashboard** — Sensor data and health metrics in one view
- **Historical Logging** — Track trends over time, not just single readings

## 🛠️ Hardware Used

| Component | Purpose |

| Raspberry Pi 3A+ | Main controller |
| Raspberry Pi Camera Module | Plant image capture |
| Capacitive Soil Moisture Sensor | Soil moisture reading |
| DHT22 Sensor | Temperature & humidity |
| BH1750 Sensor | Light intensity (lux) |
| MCP3008 ADC | Analog-to-digital conversion |

## 🧮 How It Works

1. The Pi reads sensor data and captures an image periodically
2. Image is processed locally using **HSV color analysis** to calculate a green score
3. **Excess Green Index (ExG)** provides a more sensitive vigour measure
4. Sensor readings and health metrics are sent to a laptop dashboard
5. An AI model checks for diseases and flags warnings

## 📊 Dashboard

The dashboard displays:
- Live sensor readings with timestamps
- Current plant photo
- Disease alerts with remedies
- Historical timeline (filterable by 4-hour slots)
- Manual reading history with images

## 🚀 Setup

```bash
# Install dependencies
pip install nicegui plotly

# Run the dashboard
py dashboard.py