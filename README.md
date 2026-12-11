# SIH1638 - CropNurture (Fixed & Runnable)

This version fixes the original repository's broken setup instructions, backend path handling,
missing CORS dependency, invalid Next.js config character, blank Google Maps key, and
frontend/backend port mismatch.

## Requirements (Windows)

- Python 3.12 recommended
- Node.js 18.18+ (Node 20 LTS recommended)
- npm
- Internet connection for OpenStreetMap pharmacy search

## 1. Backend

Open PowerShell in `Backend`:

```powershell
cd Backend
python -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python run.py
```

You should see Flask running at:

`http://127.0.0.1:8000`

Test:

`http://127.0.0.1:8000/health`

It should return JSON with `"status": "ok"`.

## 2. Frontend

Open a SECOND PowerShell window:

```powershell
cd frontend
npm install
npm run dev
```

Open:

`http://localhost:3000`

## 3. Crop disease prediction

Go to **Crop Analysis**, choose a clear leaf image, and click **Analyze Crop**.
The model file is already included in `Backend/models/plant_disease_model.pth`.

## 4. Pharmacy locator

The original project used a blank Google Maps API key. This fixed version does not
require a Google Maps key. It uses the browser's location permission + OpenStreetMap
data through the Flask backend.

## Common fixes

If PowerShell blocks activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Then:

```powershell
venv\Scripts\activate
```

If port 8000 is busy, stop the other Python/Flask process before starting this backend.

If the frontend says it cannot connect to the server, make sure the Backend terminal is
still running.

## Project stack

- Frontend: Next.js 14, React 18, Leaflet
- Backend: Python, Flask, Flask-CORS
- ML: PyTorch + ResNet9
- Data: Pandas + fertilizer CSV
- Maps/pharmacy search: OpenStreetMap/Overpass
