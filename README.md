# AgriSmart AI

AgriSmart AI is a Flask-based agriculture assistant that provides:

- Crop recommendations using a Random Forest classifier
- Plant disease detection through an optional TensorFlow/Keras CNN or a built-in demonstration heuristic
- Soil report OCR using Tesseract and PDF text extraction
- Login and signup with password hashing

## Features

### Crop recommendation

- **Simple mode:** select soil type, season, and water source
- **Advanced mode:** enter exact N, P, K, temperature, humidity, pH, and rainfall values
- **OCR mode:** upload a PNG, JPG, JPEG, or PDF soil report to auto-fill advanced values

The crop model is trained on 2,300 generated rows across 23 crop classes. The holdout test accuracy is 90.65%.

### Plant disease detection

The application checks for `models/plant_disease_cnn.h5`. If the trained CNN is not present, it uses a clearly labeled demonstration colour heuristic; it is not a clinically trained disease detector.

When a CNN is available, the app maps model output to the 38 PlantVillage-style disease classes in `app.py`.

## Requirements

- Python 3.9 or newer
- macOS, Linux, or Windows
- Optional: Tesseract OCR
- Optional: TensorFlow for CNN disease detection

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

For PDF OCR support, PyMuPDF is included. To enable image OCR:

```bash
# macOS
brew install tesseract

# Ubuntu/Debian
sudo apt-get install tesseract-ocr
```

To enable the optional CNN package:

```bash
python3 -m pip install tensorflow
```

Place a trained model at:

```text
models/plant_disease_cnn.h5
```

## Run the application

```bash
./run.sh
```

Or:

```bash
python3 app.py
```

Open `http://127.0.0.1:5000`.

Before deployment, set a stable secret key:

```bash
export AGRISMART_SECRET_KEY="a-long-random-secret"
python3 app.py
```

## Dataset

`data/crop_recommendation.csv` is generated with:

```bash
python3 data/generate_dataset.py
```

The profiles are broad, generated examples based on agricultural guidelines and are intended for a student project. They are not a substitute for local agronomy or field measurements.

## Train the crop model

```bash
python3 models/train_crop_model.py
```

This creates:

- `models/crop_rf_model.pkl`
- `models/crop_label_encoder.pkl`

## Project structure

```text
app.py                 Flask routes and APIs
data/                  Dataset generator and CSV
models/                Crop training and serialized model files
static/css/            Shared application styles
static/js/             Page interactions
templates/             HTML templates
uploads/               Upload directory
run.sh                 Development quick-start script
```

## API endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/api/recommend/simple` | POST | Recommend crops from simple selections |
| `/api/recommend/advanced` | POST | Recommend crops from exact soil values |
| `/api/ocr/extract` | POST | Extract soil values from an image or PDF |
| `/api/disease/detect` | POST | Detect a plant disease from a leaf image |

All API endpoints require login.

## Important note

AI recommendations are advisory. Verify crop and treatment decisions with a qualified agricultural expert, local extension service, or soil laboratory.
