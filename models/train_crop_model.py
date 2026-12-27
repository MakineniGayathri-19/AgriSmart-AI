"""
AgriSmart AI - Train Random Forest Crop Recommendation Model
Dataset: ICAR/FAO-based crop-soil parameter dataset (generated from agricultural guidelines)
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import accuracy_score, classification_report
import pickle
import os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Load dataset
df = pd.read_csv(os.path.join(BASE, "data", "crop_recommendation.csv"))
print(f"Dataset: {df.shape[0]} rows, {df['label'].nunique()} crops")

X = df[["N","P","K","temperature","humidity","ph","rainfall"]]
y = df["label"]

# Encode labels
le = LabelEncoder()
y_enc = le.fit_transform(y)

# Train/test split
X_train, X_test, y_train, y_test = train_test_split(
    X, y_enc, test_size=0.2, random_state=42, stratify=y_enc
)

# Train Random Forest (100 trees as per PPT)
rf = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
rf.fit(X_train, y_train)

y_pred = rf.predict(X_test)
acc = accuracy_score(y_test, y_pred)
print(f"✅ Accuracy: {acc*100:.2f}%")
print(classification_report(y_test, y_pred, target_names=le.classes_))

# Save model and encoder
models_dir = os.path.join(BASE, "models")
os.makedirs(models_dir, exist_ok=True)

with open(os.path.join(models_dir, "crop_rf_model.pkl"), "wb") as f:
    pickle.dump(rf, f)
with open(os.path.join(models_dir, "crop_label_encoder.pkl"), "wb") as f:
    pickle.dump(le, f)

print("✅ Model saved to models/crop_rf_model.pkl")
print("✅ Label encoder saved to models/crop_label_encoder.pkl")
