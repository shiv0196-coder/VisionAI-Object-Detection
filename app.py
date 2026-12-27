import os, io, json, sqlite3, base64
from datetime import datetime
from pathlib import Path
from flask import Flask, render_template, request, jsonify, send_from_directory
from PIL import Image
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent
UPLOAD_DIR = ROOT / "static" / "uploads"
RESULT_DIR = ROOT / "static" / "results"
DB_PATH = ROOT / "detections.db"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
RESULT_DIR.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024
MODEL_NAME = os.getenv("YOLO_MODEL", "yolov8n.pt")
CONFIDENCE = float(os.getenv("CONFIDENCE", "0.35"))
model = YOLO(MODEL_NAME)  # Downloads the pretrained model on first run.

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS scans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            source TEXT NOT NULL,
            image_path TEXT,
            total_objects INTEGER NOT NULL,
            objects_json TEXT NOT NULL
        )""")

def run_detection(image, source="upload", save=True):
    results = model.predict(image, conf=CONFIDENCE, verbose=False)
    result = results[0]
    names = result.names
    counts = {}
    objects = []
    for box in result.boxes:
        cls_id = int(box.cls[0].item())
        label = names[cls_id]
        conf = round(float(box.conf[0].item()), 4)
        counts[label] = counts.get(label, 0) + 1
        xyxy = [round(float(v), 1) for v in box.xyxy[0].tolist()]
        objects.append({"label": label, "confidence": conf, "box": xyxy})
    annotated = result.plot()
    from PIL import Image as PILImage
    out = PILImage.fromarray(annotated[:, :, ::-1])
    rel_path = None
    if save:
        filename = datetime.now().strftime("%Y%m%d_%H%M%S_%f") + ".jpg"
        out.save(RESULT_DIR / filename, quality=90)
        rel_path = "results/" + filename
        with db() as con:
            con.execute(
                "INSERT INTO scans(created_at,source,image_path,total_objects,objects_json) VALUES(?,?,?,?,?)",
                (datetime.now().isoformat(timespec="seconds"), source, rel_path, len(objects), json.dumps(objects))
            )
    buf = io.BytesIO()
    out.save(buf, format="JPEG", quality=85)
    encoded = base64.b64encode(buf.getvalue()).decode("utf-8")
    return {"image": "data:image/jpeg;base64," + encoded, "objects": objects,
            "counts": counts, "total": len(objects), "saved_path": rel_path}

@app.route("/")
def index():
    with db() as con:
        total_scans = con.execute("SELECT COUNT(*) FROM scans").fetchone()[0]
        total_objects = con.execute("SELECT COALESCE(SUM(total_objects),0) FROM scans").fetchone()[0]
        recent = con.execute("SELECT * FROM scans ORDER BY id DESC LIMIT 6").fetchall()
    return render_template("index.html", total_scans=total_scans,
                           total_objects=total_objects, recent=recent)

@app.post("/api/detect")
def detect():
    if "image" not in request.files:
        return jsonify(error="Choose an image first."), 400
    f = request.files["image"]
    if not f.filename:
        return jsonify(error="No file selected."), 400
    try:
        image = Image.open(f.stream).convert("RGB")
        if image.width * image.height > 20_000_000:
            return jsonify(error="Image is too large. Maximum is 20 megapixels."), 400
        return jsonify(run_detection(image))
    except Exception as exc:
        return jsonify(error=f"Detection failed: {str(exc)}"), 500

@app.post("/api/live")
def live_detect():
    payload = request.get_json(silent=True) or {}
    raw = payload.get("image", "")
    if "," in raw:
        raw = raw.split(",", 1)[1]
    try:
        image = Image.open(io.BytesIO(base64.b64decode(raw))).convert("RGB")
        # Live frames are not written to the history database to avoid flooding it.
        return jsonify(run_detection(image, source="webcam", save=False))
    except Exception as exc:
        return jsonify(error=f"Live detection failed: {str(exc)}"), 400

@app.get("/api/history")
def history():
    with db() as con:
        rows = con.execute("SELECT * FROM scans ORDER BY id DESC LIMIT 50").fetchall()
    return jsonify([dict(r) for r in rows])

@app.get("/results/<path:filename>")
def result_file(filename):
    return send_from_directory(RESULT_DIR, filename)

@app.get("/health")
def health():
    return jsonify(status="ok", model=MODEL_NAME, confidence=CONFIDENCE)

if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5000, debug=True)
