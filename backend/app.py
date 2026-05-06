"""
Crop Disease Detection - Gemini AI Backend
  - Receives images from ESP32-CAM
  - Uses Google Gemini Pro Vision to detect disease
  - Stores results locally (SQLite)
  - Serves REST API for dashboard
"""

import os, json, sqlite3, time, re
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import google.generativeai as genai
from PIL import Image
import io
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)

# ── Config ───────────────────────────────────────────────
UPLOAD_FOLDER = "uploads"
DB_PATH       = "detections.db"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ── Gemini Setup ─────────────────────────────────────────
API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY or API_KEY == "YOUR_GEMINI_API_KEY_HERE":
    print("\n[WARN] Gemini API Key not set in backend/.env file!")
else:
    genai.configure(api_key=API_KEY)
    print("[OK] Gemini AI configured")

model = genai.GenerativeModel('gemini-2.0-flash') # Using latest fast model

PROMPT = """
You are a plant pathologist. Analyze this image of a crop leaf.
Return only a JSON object (no markdown, no backticks) with these exact keys:
"disease": "Name of disease or 'Healthy'",
"confidence": 0.0 to 1.0,
"severity": "None/Moderate/High/Critical",
"cause": "Short explanation of the cause",
"treatment": "Direct action to take",
"fertilizer": "Suggested fertilizer or pesticide"
"""

# ── SQLite Setup ─────────────────────────────────────────
def init_db():
    con = sqlite3.connect(DB_PATH)
    con.execute("""
        CREATE TABLE IF NOT EXISTS detections (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp  TEXT,
            filename   TEXT,
            disease    TEXT,
            confidence REAL,
            severity   TEXT,
            cause      TEXT,
            treatment  TEXT,
            fertilizer TEXT
        )
    """)
    con.commit()
    con.close()

def save_detection(filename, data):
    con = sqlite3.connect(DB_PATH)
    con.execute("""
        INSERT INTO detections
        (timestamp, filename, disease, confidence, severity, cause, treatment, fertilizer)
        VALUES (?,?,?,?,?,?,?,?)
    """, (
        datetime.now().isoformat(),
        filename,
        data.get("disease", "Unknown"),
        data.get("confidence", 0.0),
        data.get("severity", "Moderate"),
        data.get("cause", ""),
        data.get("treatment", ""),
        data.get("fertilizer", ""),
    ))
    con.commit()
    con.close()

# ── Inference ────────────────────────────────────────────
def ask_gemini(image_bytes):
    if not API_KEY or API_KEY == "YOUR_GEMINI_API_KEY_HERE":
        return {"disease": "API KEY MISSING", "severity": "High", "cause": "Please set your API key in backend/.env"}

    try:
        img = Image.open(io.BytesIO(image_bytes))
        response = model.generate_content([PROMPT, img])
        
        # Extract JSON from response
        text = response.text.strip()
        # Clean up any potential markdown backticks if Gemini adds them
        json_str = re.search(r'\{.*\}', text, re.DOTALL)
        if json_str:
            return json.loads(json_str.group())
        return json.loads(text)
    except Exception as e:
        print(f"[ERROR] Gemini API error: {e}")
        return {"disease": "Error", "cause": str(e)}

# ── Routes ───────────────────────────────────────────────

FRONTEND = os.path.join(os.path.dirname(__file__), "..", "frontend")

@app.route("/")
def index():
    return send_from_directory(FRONTEND, "index.html")

@app.route("/<path:filename>")
def frontend_files(filename):
    return send_from_directory(FRONTEND, filename)

@app.route("/upload", methods=["POST"])
def upload():
    data = request.get_data()
    if not data:
        return jsonify({"error": "No image data"}), 400

    filename = f"img_{int(time.time())}.jpg"
    path = os.path.join(UPLOAD_FOLDER, filename)
    with open(path, "wb") as f:
        f.write(data)

    result = ask_gemini(data)
    save_detection(filename, result)

    print(f"[{datetime.now().strftime('%H:%M:%S')}] Detected: {result.get('disease')}")
    return jsonify(result), 200

@app.route("/api/latest", methods=["GET"])
def latest():
    con = sqlite3.connect(DB_PATH)
    row = con.execute("SELECT * FROM detections ORDER BY id DESC LIMIT 1").fetchone()
    con.close()
    if not row: return jsonify({"error": "No data"}), 404
    return jsonify(_row_to_dict(row))

@app.route("/api/history", methods=["GET"])
def history():
    limit = request.args.get("limit", 20)
    con = sqlite3.connect(DB_PATH)
    rows = con.execute("SELECT * FROM detections ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    con.close()
    return jsonify([_row_to_dict(r) for r in rows])

@app.route("/api/stats", methods=["GET"])
def stats():
    con = sqlite3.connect(DB_PATH)
    total = con.execute("SELECT COUNT(*) FROM detections").fetchone()[0]
    diseases = con.execute("SELECT disease, COUNT(*) as cnt FROM detections GROUP BY disease ORDER BY cnt DESC").fetchall()
    con.close()
    return jsonify({"total": total, "disease_counts": [{"name": d[0], "count": d[1]} for d in diseases]})

@app.route("/uploads/<filename>")
def uploaded_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

def _row_to_dict(row):
    keys = ["id","timestamp","filename","disease","confidence","severity","cause","treatment","fertilizer"]
    d = dict(zip(keys, row))
    d["image_url"] = f"/uploads/{d['filename']}"
    return d

if __name__ == "__main__":
    init_db()
    print("\n[START] Gemini-Powered Crop Server running at http://0.0.0.0:5000\n")
    app.run(host="0.0.0.0", port=5000, debug=False)
