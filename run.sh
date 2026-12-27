#!/bin/bash
# AgriSmart AI — Quick Start Script
echo "🌾 Starting AgriSmart AI..."
cd "$(dirname "$0")"

# Check if models are trained
if [ ! -f "models/crop_rf_model.pkl" ]; then
  echo "⚙️  Training crop model (first run)..."
  python3 models/train_crop_model.py
fi

echo "🚀 Launching Flask server at http://localhost:5000"
python3 app.py
