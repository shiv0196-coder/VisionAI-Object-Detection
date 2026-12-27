# VisionAI — Professional Object Detection System

A Flask + YOLO computer-vision application with image upload, live webcam inference, confidence scores, annotated output, and SQLite scan history.

## Features
- YOLOv8 pretrained object detection (80 COCO classes)
- Upload JPG/PNG/WEBP and view annotated detections
- Live webcam detection in the browser
- Adjustable confidence threshold through environment configuration
- SQLite history for uploaded-image scans
- Responsive dark dashboard and JSON API
- Health endpoint at `/health`

## Requirements
- Windows 10/11, Python 3.10–3.12 (64-bit recommended)
- VS Code
- Internet connection for first dependency/model download
- Webcam for live mode (optional)

## Setup on Windows (PowerShell terminal in VS Code)
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000. On first run, Ultralytics downloads `yolov8n.pt`. Keep the terminal open while using the app.

If PowerShell blocks activation:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```
Alternative without activation:
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

## Configuration
Set environment variables before running:
```powershell
$env:YOLO_MODEL="yolov8n.pt"
$env:CONFIDENCE="0.35"
python app.py
```
For faster inference use `yolov8n.pt`; larger model variants may improve accuracy but need more compute. CPU inference works but may be slower. A compatible NVIDIA GPU and matching PyTorch/CUDA installation can accelerate inference.

## API
- `GET /health` — app/model status
- `POST /api/detect` — multipart form field `image`; runs detection and saves scan to SQLite
- `POST /api/live` — JSON `{ "image": "data:image/jpeg;base64,..." }`; live frames are not stored
- `GET /api/history` — latest 50 scan records

## Database
SQLite creates `detections.db` automatically. `scans` stores timestamp, source, annotated image path, object count, and detection JSON. Live webcam frames are deliberately excluded to avoid flooding the database.

## Testing checklist
1. Start the server and visit `/health`; expect `{"status":"ok", ...}`.
2. Upload a clear image containing common objects (person, bottle, chair, car).
3. Confirm bounding boxes, class names, confidence values, and total count.
4. Refresh the page; uploaded scan should appear in Recent Scans.
5. Test an image with no recognizable COCO objects.
6. Try an unsupported file and a very large image; app should show an error.
7. Allow camera access and test live detection; stop camera and confirm indicator stops.
8. Check `GET /api/history` returns saved records.

## Project structure
```text
ai_object_detection_system/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
├── templates/
│   └── index.html
└── static/
    ├── app.js
    ├── style.css
    ├── uploads/
    └── results/
```

## GitHub portfolio
1. Create a public repository named `visionai-object-detection`.
2. Add this project, but do NOT commit `.venv`, `detections.db`, model weights, or personal images.
3. Add screenshots of the dashboard, annotated output, and live webcam mode to a `screenshots/` folder.
4. Update this README with your own tested hardware, inference speed, and screenshots.
5. Include a short demo video/GIF recorded by you.
6. Pin the repository on your GitHub profile.

## Interview explanation
"I built a computer-vision web application using YOLO and Flask. It accepts image uploads and webcam frames, performs object detection, displays bounding boxes and confidence scores, and stores uploaded-image scan metadata in SQLite. I separated inference logic from the UI/API and added validation, a health endpoint, and a test checklist."

## Important notes
- This is a portfolio/learning project, not a safety-critical surveillance system.
- Use images and camera feeds only with appropriate consent.
- Do not expose the development server directly to the public internet. For deployment, add authentication, CSRF/rate limiting, secure file handling, production WSGI hosting, and privacy controls.
