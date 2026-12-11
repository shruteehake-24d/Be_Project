from pathlib import Path
import io
import os

import pandas as pd
import requests
import torch
from flask import Flask, jsonify, render_template, request
from flask_cors import CORS
from PIL import Image, UnidentifiedImageError
from torchvision import transforms

from utils.model import ResNet9
from utils.fertilizer import fertilizer_dic
from utils.disease import disease_dic

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "models" / "plant_disease_model.pth"
FERTILIZER_DATA = BASE_DIR / "Data" / "fertilizer.csv"

disease_classes = [
    "Apple___Apple_scab",
    "Apple___Black_rot",
    "Apple___Cedar_apple_rust",
    "Apple___healthy",
    "Blueberry___healthy",
    "Cherry_(including_sour)___Powdery_mildew",
    "Cherry_(including_sour)___healthy",
    "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot",
    "Corn_(maize)___Common_rust_",
    "Corn_(maize)___Northern_Leaf_Blight",
    "Corn_(maize)___healthy",
    "Grape___Black_rot",
    "Grape___Esca_(Black_Measles)",
    "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)",
    "Grape___healthy",
    "Orange___Haunglongbing_(Citrus_greening)",
    "Peach___Bacterial_spot",
    "Peach___healthy",
    "Pepper,_bell___Bacterial_spot",
    "Pepper,_bell___healthy",
    "Potato___Early_blight",
    "Potato___Late_blight",
    "Potato___healthy",
    "Raspberry___healthy",
    "Soybean___healthy",
    "Squash___Powdery_mildew",
    "Strawberry___Leaf_scorch",
    "Strawberry___healthy",
    "Tomato___Bacterial_spot",
    "Tomato___Early_blight",
    "Tomato___Late_blight",
    "Tomato___Leaf_Mold",
    "Tomato___Septoria_leaf_spot",
    "Tomato___Spider_mites Two-spotted_spider_mite",
    "Tomato___Target_Spot",
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
    "Tomato___Tomato_mosaic_virus",
    "Tomato___healthy",
]

if not MODEL_PATH.exists():
    raise FileNotFoundError(f"Model file not found: {MODEL_PATH}")

device = torch.device("cpu")
disease_model = ResNet9(3, len(disease_classes))
disease_model.load_state_dict(torch.load(MODEL_PATH, map_location=device))
disease_model.to(device)
disease_model.eval()

app = Flask(__name__)
CORS(app)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

IMAGE_TRANSFORM = transforms.Compose([
    transforms.Resize((256, 256)),
    transforms.ToTensor(),
])


def weather_fetch(city_name):
    """Return temperature and humidity when a valid OpenWeather key is configured."""
    api_key = os.getenv("OPENWEATHER_API_KEY", "").strip()
    if not api_key:
        return None

    try:
        response = requests.get(
            "https://api.openweathermap.org/data/2.5/weather",
            params={"appid": api_key, "q": city_name},
            timeout=8,
        )
        response.raise_for_status()
        data = response.json()
        if "main" not in data:
            return None
        return round(data["main"]["temp"] - 273.15, 2), data["main"]["humidity"]
    except requests.RequestException:
        return None


def predict_image(image_bytes):
    try:
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("The uploaded file is not a valid image.") from exc

    tensor = IMAGE_TRANSFORM(image).unsqueeze(0).to(device)

    with torch.inference_mode():
        output = disease_model(tensor)
        probabilities = torch.softmax(output, dim=1)
        confidence, index = torch.max(probabilities, dim=1)

    prediction = disease_classes[index.item()]
    return prediction, round(float(confidence.item()) * 100, 2)


@app.get("/")
def home():
    return jsonify({
        "service": "CropNurture API",
        "status": "running",
        "endpoints": ["/health", "/disease-predict", "/nearby-pharmacies", "/top-pharmacists"],
    })


@app.get("/health")
def health():
    return jsonify({"status": "ok", "model_loaded": True})


@app.post("/disease-predict")
def disease_prediction():
    if "file" not in request.files:
        return jsonify({"error": "No image file was uploaded."}), 400

    file = request.files["file"]
    if not file or not file.filename:
        return jsonify({"error": "Please select an image file."}), 400

    try:
        prediction, confidence = predict_image(file.read())
        recommendation = disease_dic.get(
            prediction, "No management information is available for this prediction."
        )
        return jsonify({
            "prediction": prediction,
            "confidence": confidence,
            "recommendation": recommendation,
        })
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception:
        app.logger.exception("Disease prediction failed")
        return jsonify({"error": "Prediction failed. Please try another crop image."}), 500


@app.route("/fertilizer", methods=["GET", "POST"])
def fertilizer_recommendation():
    if request.method == "GET":
        return jsonify({"message": "Send cropname, nitrogen, phosphorous and pottasium as form data."})

    try:
        crop_name = request.form["cropname"]
        nitrogen = int(request.form["nitrogen"])
        phosphorous = int(request.form["phosphorous"])
        pottasium = int(request.form["pottasium"])

        df = pd.read_csv(FERTILIZER_DATA)
        matches = df[df["Crop"].astype(str).str.lower() == crop_name.lower()]
        if matches.empty:
            return jsonify({"error": "Crop not found."}), 404

        row = matches.iloc[0]
        differences = {
            "N": row["N"] - nitrogen,
            "P": row["P"] - phosphorous,
            "K": row["K"] - pottasium,
        }
        nutrient = max(differences, key=lambda key: abs(differences[key]))
        diff = differences[nutrient]

        key_map = {
            "N": "NHigh" if diff < 0 else "Nlow",
            "P": "PHigh" if diff < 0 else "Plow",
            "K": "KHigh" if diff < 0 else "Klow",
        }
        key = key_map[nutrient]
        return jsonify({
            "crop": crop_name,
            "recommendation": fertilizer_dic.get(key, "No recommendation available."),
        })
    except (KeyError, ValueError) as exc:
        return jsonify({"error": f"Invalid fertilizer input: {exc}"}), 400


@app.post("/nearby-pharmacies")
def nearby_pharmacies():
    """Find nearby pharmacies using OpenStreetMap Overpass; no Google API key is required."""
    data = request.get_json(silent=True) or {}
    try:
        lat = float(data["lat"])
        lng = float(data["lng"])
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "Valid lat and lng are required."}), 400

    query = f"""
    [out:json][timeout:15];
    (
      node["amenity"="pharmacy"](around:5000,{lat},{lng});
      way["amenity"="pharmacy"](around:5000,{lat},{lng});
    );
    out center tags;
    """
    try:
        response = requests.post(
            "https://overpass-api.de/api/interpreter",
            data=query,
            headers={"User-Agent": "CropNurture/1.0"},
            timeout=20,
        )
        response.raise_for_status()
        elements = response.json().get("elements", [])
    except requests.RequestException:
        return jsonify({"results": [], "error": "Pharmacy service is temporarily unavailable."}), 502

    results = []
    for item in elements:
        tags = item.get("tags", {})
        center = item.get("center", {})
        item_lat = item.get("lat", center.get("lat"))
        item_lng = item.get("lon", center.get("lon"))
        if item_lat is None or item_lng is None:
            continue
        results.append({
            "name": tags.get("name", "Pharmacy"),
            "vicinity": tags.get("addr:street") or tags.get("addr:full") or "Nearby",
            "geometry": {"location": {"lat": item_lat, "lng": item_lng}},
        })
        if len(results) >= 30:
            break

    return jsonify({"results": results})


@app.get("/top-pharmacists")
def top_pharmacists():
    return jsonify([
        {"name": "Local pharmacy search", "location": "Use your current location", "contact": ""},
        {"name": "Nearby pharmacies", "location": "OpenStreetMap powered", "contact": ""},
    ])


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=True)
