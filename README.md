# 🌱 PlantBOT — IoT Plant Health Monitoring System

A low-cost (~₹7,300), benchtop IoT plant-health diagnostic and microclimate
monitoring station using a split edge–hub architecture
(Raspberry Pi 3A+ edge node paired with a Windows laptop analytics hub).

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
| Raindrop Module | Trace water on leaf surface |
| ADS1115 ADC | Analog-to-digital conversion |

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

