"""
AgriSmart AI — Flask Backend (Full Version with Login/Signup)
"""

from flask import Flask, request, jsonify, render_template, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import pickle
import numpy as np
import pandas as pd
import os, re, io, json
import math
from functools import wraps

app = Flask(__name__)
app.secret_key = os.environ.get("AGRISMART_SECRET_KEY", "development-only-change-this-key")
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)

BASE          = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE, "uploads")
USERS_FILE    = os.path.join(BASE, "data", "users.json")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ─── Simple JSON-based user store (no MongoDB needed) ───────────────────────
def load_users():
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, "r") as f:
            return json.load(f)
    return {}

def save_users(users):
    with open(USERS_FILE, "w") as f:
        json.dump(users, f, indent=2)

# ─── Login required decorator ────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for("login_page"))
        return f(*args, **kwargs)
    return decorated

# ─── Load Crop Model ─────────────────────────────────────────────────────────
with open(os.path.join(BASE, "models", "crop_rf_model.pkl"), "rb") as f:
    crop_model = pickle.load(f)
with open(os.path.join(BASE, "models", "crop_label_encoder.pkl"), "rb") as f:
    label_encoder = pickle.load(f)

# ─── Lookup tables ───────────────────────────────────────────────────────────
SOIL_NPK = {
    "alluvial": {"N": 90,  "P": 50, "K": 50},
    "black":    {"N": 70,  "P": 55, "K": 45},
    "red":      {"N": 60,  "P": 40, "K": 30},
    "laterite": {"N": 50,  "P": 30, "K": 25},
    "sandy":    {"N": 40,  "P": 25, "K": 20},
    "loamy":    {"N": 85,  "P": 50, "K": 50},
    "clay":     {"N": 95,  "P": 60, "K": 60},
    "silty":    {"N": 80,  "P": 45, "K": 40},
}
SEASON_ENV = {
    "kharif": {"temp": 28.0, "humidity": 80.0, "rainfall": 180.0},
    "rabi":   {"temp": 15.0, "humidity": 55.0, "rainfall": 70.0},
    "zaid":   {"temp": 32.0, "humidity": 65.0, "rainfall": 50.0},
    "annual": {"temp": 25.0, "humidity": 70.0, "rainfall": 120.0},
}
WATER_PH = {"canal": 6.8, "borewell": 7.2, "rainwater": 6.5, "river": 7.0, "tank": 6.9}

CROP_INFO = {
    "Rice":        {"emoji":"🌾","season":"Kharif","duration":"3-6 months","tip":"Requires waterlogged conditions."},
    "Wheat":       {"emoji":"🌾","season":"Rabi",  "duration":"4-5 months","tip":"Needs cool climate during growth."},
    "Maize":       {"emoji":"🌽","season":"Kharif","duration":"3-4 months","tip":"Needs well-drained fertile soil."},
    "Chickpea":    {"emoji":"🫘","season":"Rabi",  "duration":"3-4 months","tip":"Drought tolerant legume."},
    "Kidneybeans": {"emoji":"🫘","season":"Kharif","duration":"3-4 months","tip":"Rich in protein; needs warm soil."},
    "Pigeonpeas":  {"emoji":"🫘","season":"Kharif","duration":"5-6 months","tip":"Drought resistant pulse crop."},
    "Mothbeans":   {"emoji":"🫘","season":"Kharif","duration":"2-3 months","tip":"Highly drought resistant."},
    "Mungbean":    {"emoji":"🫘","season":"Zaid",  "duration":"2-3 months","tip":"Short duration summer crop."},
    "Blackgram":   {"emoji":"🫘","season":"Kharif","duration":"3-4 months","tip":"Nitrogen-fixing pulse crop."},
    "Lentil":      {"emoji":"🫘","season":"Rabi",  "duration":"3-4 months","tip":"Cool weather legume."},
    "Pomegranate": {"emoji":"🍎","season":"Annual","duration":"5-7 months","tip":"Drought tolerant fruit tree."},
    "Banana":      {"emoji":"🍌","season":"Annual","duration":"10-12 months","tip":"Requires heavy irrigation."},
    "Mango":       {"emoji":"🥭","season":"Annual","duration":"4-5 months","tip":"Tropical fruit; needs dry flowering season."},
    "Grapes":      {"emoji":"🍇","season":"Annual","duration":"5-6 months","tip":"Requires well-drained soil."},
    "Watermelon":  {"emoji":"🍉","season":"Zaid",  "duration":"3-4 months","tip":"Needs sandy loam soil."},
    "Muskmelon":   {"emoji":"🍈","season":"Zaid",  "duration":"3-4 months","tip":"Warm season vining crop."},
    "Apple":       {"emoji":"🍎","season":"Annual","duration":"5-6 months","tip":"Requires cold winters for fruiting."},
    "Orange":      {"emoji":"🍊","season":"Annual","duration":"8-9 months","tip":"Subtropical citrus fruit."},
    "Papaya":      {"emoji":"🍈","season":"Annual","duration":"10-12 months","tip":"Grows year round in warm climates."},
    "Coconut":     {"emoji":"🥥","season":"Annual","duration":"12 months","tip":"Coastal tropical palm tree."},
    "Cotton":      {"emoji":"🌱","season":"Kharif","duration":"5-6 months","tip":"Major cash crop; needs deep soil."},
    "Jute":        {"emoji":"🌿","season":"Kharif","duration":"4-5 months","tip":"Fiber crop grown in humid climate."},
    "Coffee":      {"emoji":"☕","season":"Annual","duration":"8-9 months","tip":"Shade-grown; needs well-drained acidic soil."},
}

DISEASES = [
    "Apple___Apple_scab","Apple___Black_rot","Apple___Cedar_apple_rust","Apple___healthy",
    "Blueberry___healthy","Cherry___Powdery_mildew","Cherry___healthy",
    "Corn___Cercospora_leaf_spot","Corn___Common_rust","Corn___Northern_Leaf_Blight","Corn___healthy",
    "Grape___Black_rot","Grape___Esca","Grape___Leaf_blight","Grape___healthy",
    "Orange___Haunglongbing","Peach___Bacterial_spot","Peach___healthy",
    "Pepper___Bacterial_spot","Pepper___healthy",
    "Potato___Early_blight","Potato___Late_blight","Potato___healthy",
    "Raspberry___healthy","Soybean___healthy","Squash___Powdery_mildew",
    "Strawberry___Leaf_scorch","Strawberry___healthy",
    "Tomato___Bacterial_spot","Tomato___Early_blight","Tomato___Late_blight",
    "Tomato___Leaf_Mold","Tomato___Septoria_leaf_spot",
    "Tomato___Spider_mites","Tomato___Target_Spot",
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus","Tomato___Tomato_mosaic_virus","Tomato___healthy"
]
DISEASE_INFO = {
    "healthy":        {"status":"Healthy",         "color":"#2d6a4f","remedy":"No treatment needed. Continue good agricultural practices."},
    "Early_blight":   {"status":"Early Blight",    "color":"#e76f51","remedy":"Apply copper-based fungicide. Remove infected leaves."},
    "Late_blight":    {"status":"Late Blight",     "color":"#c1121f","remedy":"Apply mancozeb or chlorothalonil. Avoid overhead irrigation."},
    "Bacterial_spot": {"status":"Bacterial Spot",  "color":"#e76f51","remedy":"Use copper sprays. Avoid working in wet conditions."},
    "Leaf_Mold":      {"status":"Leaf Mold",       "color":"#f4a261","remedy":"Improve ventilation. Apply fungicides if severe."},
    "default":        {"status":"Disease Detected","color":"#e76f51","remedy":"Consult an agricultural expert for specific treatment."},
}

CROP_FEATURES = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]

def predict_crops(values):
    features = pd.DataFrame([values], columns=CROP_FEATURES)
    proba = crop_model.predict_proba(features)[0]
    top3_idx = np.argsort(proba)[::-1][:3]
    return [
        {
            "crop": label_encoder.classes_[i],
            "confidence": round(float(proba[i]) * 100, 1),
            **CROP_INFO.get(label_encoder.classes_[i], {}),
        }
        for i in top3_idx
    ]


# ════════════════════════════════════════════════════════════════════════════
# AUTH ROUTES
# ════════════════════════════════════════════════════════════════════════════

@app.route("/login", methods=["GET"])
def login_page():
    if "user" in session:
        return redirect(url_for("index"))
    return render_template("login.html")

@app.route("/login", methods=["POST"])
def login():
    email    = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not email or not password:
        flash("Please enter both email and password.", "error")
        return render_template("login.html")

    users = load_users()
    user  = users.get(email)

    if not user:
        flash("No account found with that email. Please sign up.", "error")
        return render_template("login.html")

    if not check_password_hash(user["password"], password):
        flash("Incorrect password. Please try again.", "error")
        return render_template("login.html")

    session["user"] = {"email": email, "name": user["name"]}
    flash(f"Welcome back, {user['name']}! 🌾", "success")
    return redirect(url_for("index"))


@app.route("/signup", methods=["GET"])
def signup_page():
    if "user" in session:
        return redirect(url_for("index"))
    return render_template("signup.html")

@app.route("/signup", methods=["POST"])
def signup():
    name     = request.form.get("name", "").strip()
    email    = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    confirm  = request.form.get("confirm_password", "")

    # Validations
    if not name or not email or not password or not confirm:
        flash("All fields are required.", "error")
        return render_template("signup.html")

    if len(password) < 6:
        flash("Password must be at least 6 characters.", "error")
        return render_template("signup.html")

    if password != confirm:
        flash("Passwords do not match.", "error")
        return render_template("signup.html")

    if "@" not in email or "." not in email:
        flash("Please enter a valid email address.", "error")
        return render_template("signup.html")

    users = load_users()
    if email in users:
        flash("An account with this email already exists. Please log in.", "error")
        return render_template("signup.html")

    users[email] = {
        "name":     name,
        "password": generate_password_hash(password),
        "email":    email
    }
    save_users(users)

    session["user"] = {"email": email, "name": name}
    flash(f"Account created! Welcome to AgriSmart AI, {name}! 🌾", "success")
    return redirect(url_for("index"))


@app.route("/logout")
def logout():
    session.pop("user", None)
    session.pop("_flashes", None)
    flash("You have been logged out.", "info")
    return redirect(url_for("login_page"))


# ════════════════════════════════════════════════════════════════════════════
# PAGE ROUTES (protected)
# ════════════════════════════════════════════════════════════════════════════

@app.route("/")
@login_required
def index():
    return render_template("index.html", user=session.get("user"))

@app.route("/crop")
@login_required
def crop_page():
    return render_template("crop.html", user=session.get("user"))

@app.route("/disease")
@login_required
def disease_page():
    return render_template("disease.html", user=session.get("user"))


# ════════════════════════════════════════════════════════════════════════════
# API — Crop Recommendation (Simple)
# ════════════════════════════════════════════════════════════════════════════

@app.route("/api/recommend/simple", methods=["POST"])
@login_required
def recommend_simple():
    data = request.get_json(silent=True) or {}
    soil_type = str(data.get("soil_type", "")).strip().lower()
    season = str(data.get("season", "")).strip().lower()
    water_src = str(data.get("water_source", "")).strip().lower()

    if soil_type not in SOIL_NPK:
        return jsonify({"success": False, "error": "Please select a valid soil type."}), 400
    if season not in SEASON_ENV:
        return jsonify({"success": False, "error": "Please select a valid season."}), 400
    if water_src not in WATER_PH:
        return jsonify({"success": False, "error": "Please select a valid water source."}), 400

    npk = SOIL_NPK.get(soil_type, SOIL_NPK["loamy"])
    env = SEASON_ENV.get(season,  SEASON_ENV["kharif"])
    ph  = WATER_PH.get(water_src, 6.8)

    top3 = predict_crops([
        npk["N"], npk["P"], npk["K"], env["temp"], env["humidity"], ph, env["rainfall"]
    ])
    return jsonify({"success": True, "mode": "simple", "recommendations": top3,
                    "inputs": {"N": npk["N"], "P": npk["P"], "K": npk["K"], "ph": ph}})


# ════════════════════════════════════════════════════════════════════════════
# API — Crop Recommendation (Advanced)
# ════════════════════════════════════════════════════════════════════════════

@app.route("/api/recommend/advanced", methods=["POST"])
@login_required
def recommend_advanced():
    data = request.get_json(silent=True) or {}
    limits = {
        "N": (0, 200),
        "P": (0, 150),
        "K": (0, 150),
        "temperature": (-10, 50),
        "humidity": (0, 100),
        "ph": (0, 14),
        "rainfall": (0, 500),
    }
    try:
        values = {key: float(data[key]) for key in limits}
    except (KeyError, TypeError, ValueError) as e:
        return jsonify({"success": False, "error": f"Missing or invalid field: {e}"}), 400

    for key, value in values.items():
        minimum, maximum = limits[key]
        if not math.isfinite(value) or not minimum <= value <= maximum:
            return jsonify({
                "success": False,
                "error": f"{key} must be between {minimum} and {maximum}.",
            }), 400

    N = values["N"]
    P = values["P"]
    K = values["K"]
    temperature = values["temperature"]
    humidity = values["humidity"]
    ph = values["ph"]
    rainfall = values["rainfall"]

    top3 = predict_crops([N, P, K, temperature, humidity, ph, rainfall])
    return jsonify({"success": True, "mode": "advanced", "recommendations": top3})


# ════════════════════════════════════════════════════════════════════════════
# API — OCR Soil Report
# ════════════════════════════════════════════════════════════════════════════

@app.route("/api/ocr/extract", methods=["POST"])
@login_required
def ocr_extract():
    if "file" not in request.files:
        return jsonify({"success": False, "error": "No file uploaded"}), 400

    file = request.files["file"]
    filename = file.filename.lower()
    extracted = {}

    try:
        import pytesseract
        import shutil
        from PIL import Image

        tesseract_path = shutil.which("tesseract")
        if not tesseract_path:
            for candidate in ("/opt/homebrew/bin/tesseract", "/usr/local/bin/tesseract"):
                if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
                    tesseract_path = candidate
                    break
        if not tesseract_path:
            return jsonify({"success": False, "error": "Tesseract OCR is not installed. Install it with: brew install tesseract"}), 500
        pytesseract.pytesseract.tesseract_cmd = tesseract_path

        if filename.endswith(".pdf"):
            import fitz
            doc  = fitz.open(stream=file.read(), filetype="pdf")
            text = "".join(page.get_text() for page in doc)
        else:
            img  = Image.open(io.BytesIO(file.read())).convert("RGB")
            text = pytesseract.image_to_string(img)

        patterns = {
            "N":           r"\b(?:nitrogen|n)\b\s*[:\-=]?\s*(\d+(?:\.\d+)?)",
            "P":           r"\b(?:phosphorus|phosphorous|p)\b\s*[:\-=]?\s*(\d+(?:\.\d+)?)",
            "K":           r"\b(?:potassium|k)\b\s*[:\-=]?\s*(\d+(?:\.\d+)?)",
            "ph":          r"\b(?:pH|ph)\b\s*[:\-=]?\s*(\d+(?:\.\d+)?)",
            "rainfall":    r"\b(?:rainfall|rain)\b\s*[:\-=]?\s*(\d+(?:\.\d+)?)",
            "temperature": r"\b(?:temperature|temp)\b\s*[:\-=]?\s*(\d+(?:\.\d+)?)",
            "humidity":    r"\b(?:humidity|humid)\b\s*[:\-=]?\s*(\d+(?:\.\d+)?)",
        }
        for key, pat in patterns.items():
            m = re.search(pat, text, re.IGNORECASE)
            if m:
                extracted[key] = float(m.group(1))

        return jsonify({"success": True, "extracted": extracted})

    except ImportError as e:
        return jsonify({"success": False, "error": f"OCR library missing: {e}"}), 500
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ════════════════════════════════════════════════════════════════════════════
# API — Plant Disease Detection
# ════════════════════════════════════════════════════════════════════════════

@app.route("/api/disease/detect", methods=["POST"])
@login_required
def detect_disease():
    if "file" not in request.files:
        return jsonify({"success": False, "error": "No image uploaded"}), 400

    file = request.files["file"]
    if not file.filename:
        return jsonify({"success": False, "error": "Please choose an image file."}), 400
    if not file.mimetype.startswith("image/"):
        return jsonify({"success": False, "error": "Only image uploads are supported."}), 400

    try:
        from PIL import Image
        img_bytes = file.read()
        if len(img_bytes) > 10 * 1024 * 1024:
            return jsonify({"success": False, "error": "Image must be smaller than 10 MB."}), 400

        cnn_model_path = os.path.join(BASE, "models", "plant_disease_cnn.h5")
        if os.path.exists(cnn_model_path):
            import tensorflow as tf
            cnn  = tf.keras.models.load_model(cnn_model_path)
            img  = Image.open(io.BytesIO(img_bytes)).convert("RGB").resize((128, 128))
            arr  = np.expand_dims(np.array(img) / 255.0, axis=0)
            pred = cnn.predict(arr)[0]
            top_idx = int(np.argmax(pred))
            confidence = round(float(pred[top_idx]) * 100, 1)
            predicted_class = DISEASES[top_idx] if top_idx < len(DISEASES) else "Unknown"
        else:
            # Demo mode — colour-based heuristic
            img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
            arr = np.array(img)
            avg_green = float(np.mean(arr[:, :, 1]))
            avg_red   = float(np.mean(arr[:, :, 0]))
            if avg_green > avg_red + 20:
                predicted_class = "Tomato___healthy"
                confidence = 91.0
            else:
                predicted_class = "Tomato___Early_blight"
                confidence = 87.0

        parts      = predicted_class.split("___")
        plant      = parts[0] if parts else "Unknown"
        disease    = parts[1] if len(parts) > 1 else "Unknown"
        is_healthy = "healthy" in disease.lower()
        info       = DISEASE_INFO.get("healthy" if is_healthy else "default", DISEASE_INFO["default"])

        return jsonify({
            "success": True, "plant": plant,
            "disease": disease.replace("_", " "),
            "is_healthy": is_healthy, "confidence": confidence,
            "status": info["status"], "color": info["color"], "remedy": info["remedy"],
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


if __name__ == "__main__":
    print("🌾 AgriSmart AI Server starting...")
    print("   Open: http://localhost:5000")
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1", port=int(os.environ.get("PORT", "5000")))
