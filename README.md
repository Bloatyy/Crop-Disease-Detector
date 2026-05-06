# 🌿 Crop Disease Early Detection System — Setup Guide

## Step 1: Download Dataset
  kaggle datasets download -d emmarex/plantdisease
  Unzip into: training/PlantVillage/

## Step 2: Train Model
  cd training
  pip install tensorflow pillow numpy
  python train_model.py
  → Saves model to backend/model/crop_model.h5

## Step 3: Run Backend
  cd backend
  pip install -r requirements.txt
  python app.py
  → Runs at http://0.0.0.0:5000

## Step 4: Open Dashboard
  Open frontend/index.html in browser

## Step 5: Flash ESP32-CAM
  1. Edit arduino/esp32cam_upload.ino with your WiFi + server IP
  2. Board: AI Thinker ESP32-CAM | Speed: 115200
  3. GPIO0 → GND during upload, remove after, press RST

## Find your PC IP
  Run: ipconfig   (look for IPv4 under your WiFi adapter)
