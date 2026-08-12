"""
FaceTrack Attendance — Backend (Flask)
========================================
Matches the API contract the frontend (camera.js / login.html / records.html)
already expects. Run this, then update frontend fetch() URLs to point here
(e.g. http://127.0.0.1:5000/api/...).

Install dependencies first:  pip install -r requirements.txt
Run:                          python app.py
"""

import base64
import io
import sqlite3
from datetime import datetime, date

import face_recognition
import numpy as np
from PIL import Image
from flask import Flask, request, jsonify, g
from flask_cors import CORS

app = Flask(__name__)
CORS(app)  # allows the frontend (opened via Live Server on a different port) to call this API

DB_PATH = "attendance.db"
FACE_MATCH_TOLERANCE = 0.5   # lower = stricter match. 0.5-0.6 is typical.


# ---------------------------------------------------------------------------
# Database setup
# ---------------------------------------------------------------------------
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            roll_no TEXT UNIQUE NOT NULL,
            class_name TEXT,
            face_encoding BLOB NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'present',
            FOREIGN KEY (student_id) REFERENCES students (id),
            UNIQUE(student_id, date)
        )
    """)
    # simple hardcoded teacher login for demo — replace with a real users table later
    conn.execute("""
        CREATE TABLE IF NOT EXISTS teachers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)
    conn.execute("""
        INSERT OR IGNORE INTO teachers (email, password) VALUES ('teacher@test.com', '123456')
    """)
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def decode_base64_image(base64_string):
    """Convert 'data:image/jpeg;base64,....' string sent by the browser into a numpy array."""
    header, encoded = base64_string.split(",", 1)
    img_bytes = base64.b64decode(encoded)
    img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
    return np.array(img)


def encoding_to_blob(encoding: np.ndarray) -> bytes:
    return encoding.astype(np.float64).tobytes()


def blob_to_encoding(blob: bytes) -> np.ndarray:
    return np.frombuffer(blob, dtype=np.float64)


# ---------------------------------------------------------------------------
# Routes — Auth
# ---------------------------------------------------------------------------
@app.route("/api/auth/login", methods=["POST"])
def login():
    data = request.get_json()
    email = data.get("email", "")
    password = data.get("password", "")

    db = get_db()
    row = db.execute(
        "SELECT * FROM teachers WHERE email = ? AND password = ?", (email, password)
    ).fetchone()

    if row:
        return jsonify({"success": True})
    return jsonify({"success": False, "message": "Invalid email or password"}), 401


# ---------------------------------------------------------------------------
# Routes — Register student face
# ---------------------------------------------------------------------------
@app.route("/api/students/register", methods=["POST"])
def register_student():
    data = request.get_json()
    name = data.get("name")
    roll_no = data.get("roll_no")
    class_name = data.get("className")
    image_b64 = data.get("image")

    if not all([name, roll_no, image_b64]):
        return jsonify({"success": False, "message": "Missing required fields"}), 400

    try:
        image = decode_base64_image(image_b64)
    except Exception:
        return jsonify({"success": False, "message": "Invalid image data"}), 400

    face_locations = face_recognition.face_locations(image)
    if len(face_locations) == 0:
        return jsonify({"success": False, "message": "No face detected. Try again with better lighting."}), 400
    if len(face_locations) > 1:
        return jsonify({"success": False, "message": "Multiple faces detected. Only one person should be in frame."}), 400

    encodings = face_recognition.face_encodings(image, face_locations)
    face_encoding = encodings[0]

    db = get_db()
    try:
        db.execute(
            "INSERT INTO students (name, roll_no, class_name, face_encoding) VALUES (?, ?, ?, ?)",
            (name, roll_no, class_name, encoding_to_blob(face_encoding)),
        )
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({"success": False, "message": "A student with this roll number already exists."}), 409

    return jsonify({"success": True})


# ---------------------------------------------------------------------------
# Routes — Recognize face + mark attendance
# ---------------------------------------------------------------------------
@app.route("/api/attendance/mark", methods=["POST"])
def mark_attendance():
    data = request.get_json()
    image_b64 = data.get("image")

    if not image_b64:
        return jsonify({"success": False, "message": "No image provided"}), 400

    try:
        image = decode_base64_image(image_b64)
    except Exception:
        return jsonify({"success": False, "message": "Invalid image data"}), 400

    face_locations = face_recognition.face_locations(image)
    if len(face_locations) == 0:
        return jsonify({"success": False, "message": "No face detected"}), 200

    unknown_encodings = face_recognition.face_encodings(image, face_locations)
    unknown_encoding = unknown_encodings[0]

    db = get_db()
    students = db.execute("SELECT * FROM students").fetchall()

    if len(students) == 0:
        return jsonify({"success": False, "message": "No registered students yet"}), 200

    known_encodings = [blob_to_encoding(s["face_encoding"]) for s in students]
    distances = face_recognition.face_distance(known_encodings, unknown_encoding)
    best_match_index = int(np.argmin(distances))
    best_distance = distances[best_match_index]

    if best_distance > FACE_MATCH_TOLERANCE:
        return jsonify({"success": False, "message": "Face not recognized"}), 200

    confidence = round((1 - best_distance) * 100, 1)
    matched_student = students[best_match_index]
    today = date.today().isoformat()
    now_time = datetime.now().strftime("%I:%M %p")

    # avoid duplicate attendance for the same day
    existing = db.execute(
        "SELECT * FROM attendance WHERE student_id = ? AND date = ?",
        (matched_student["id"], today),
    ).fetchone()

    if not existing:
        db.execute(
            "INSERT INTO attendance (student_id, date, time, status) VALUES (?, ?, ?, 'present')",
            (matched_student["id"], today, now_time),
        )
        db.commit()
        marked_time = now_time
    else:
        marked_time = existing["time"]  # already marked earlier today

    return jsonify({
        "success": True,
        "name": matched_student["name"],
        "roll_no": matched_student["roll_no"],
        "time": marked_time,
        "confidence": confidence,
    })


# ---------------------------------------------------------------------------
# Routes — Attendance records
# ---------------------------------------------------------------------------
@app.route("/api/attendance/records", methods=["GET"])
def get_records():
    query_date = request.args.get("date", date.today().isoformat())

    db = get_db()
    students = db.execute("SELECT * FROM students").fetchall()
    attendance_today = db.execute(
        "SELECT * FROM attendance WHERE date = ?", (query_date,)
    ).fetchall()

    attendance_map = {row["student_id"]: row for row in attendance_today}

    records = []
    for student in students:
        att = attendance_map.get(student["id"])
        records.append({
            "name": student["name"],
            "roll_no": student["roll_no"],
            "className": student["class_name"],
            "time": att["time"] if att else "--",
            "status": "present" if att else "absent",
        })

    return jsonify(records)


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)
