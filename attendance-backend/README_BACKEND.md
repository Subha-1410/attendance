# FaceTrack Attendance — Backend (Flask + face_recognition)

## 1. Install pannunga

Terminal la (VS Code kulla irukura terminal use pannunga — `Ctrl + ~`):

```bash
cd attendance-backend
pip install -r requirements.txt
```

### ⚠️ Important — `face_recognition` install panna problem aana:
`face_recognition` library internally `dlib` use pannuthu, adhu install panna konjam
kastam (especially Windows la). Idha follow pannunga:

- **Windows:** [CMake](https://cmake.org/download/) install pannunga + Visual Studio
  "Desktop development with C++" workload install pannunga, apparam
  `pip install dlib` try pannunga, apparam `pip install face_recognition`.
- **Mac:** `brew install cmake` apparam `pip install face_recognition`.
- **Linux:** `sudo apt install cmake` apparam `pip install face_recognition`.
- Idhu ellame kastama irundha, **Anaconda** use pannunga —
  `conda install -c conda-forge dlib` mudhalla clean ah work aagum.

## 2. Run pannunga

```bash
python app.py
```

Idhu run aana:
- `attendance.db` (SQLite file) automatic ah create aagum unga folder la
- Server `http://127.0.0.1:5000` la start aagum
- Terminal la "Running on http://127.0.0.1:5000" nu message varum

## 3. Frontend ah backend kitta connect pannunga

`attendance-frontend/static/js/camera.js` file open pannunga, andha
mock functions ah idha vachi replace pannunga:

```js
async function registerStudentFace({ name, roll_no, className, image }) {
  const res = await fetch("http://127.0.0.1:5000/api/students/register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, roll_no, className, image }),
  });
  return await res.json();
}

async function recognizeAndMark({ image }) {
  const res = await fetch("http://127.0.0.1:5000/api/attendance/mark", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ image }),
  });
  return await res.json();
}
```

`login.html` oda script tag kulla irukura mock check ah idha vachi replace pannunga:

```js
const res = await fetch("http://127.0.0.1:5000/api/auth/login", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ email, password }),
});
const data = await res.json();
if (data.success) window.location.href = "attendance.html";
else errorEl.style.display = "block";
```

`records.html` la irukura `MOCK_RECORDS` array ah idha vachi replace pannunga:

```js
const res = await fetch("http://127.0.0.1:5000/api/attendance/records");
const MOCK_RECORDS = await res.json();   // rename variable if you like
```

**Test login:** email `teacher@test.com`, password `123456` (already database la irukku,
`init_db()` function la hardcode pannirukken — real project ku pannina, idha
proper password hashing + a real users table ah maathikonga).

## 4. Two servers run aaganum (same time)

- **Backend:** `python app.py` → terminal 1 la run pannunga (port 5000)
- **Frontend:** Live Server → VS Code la (usually port 5500)

Rendume same time la run aana dhan work aagum — browser la frontend open
pannitu, adhu backend ku fetch() calls anuppum.

## 5. Files structure (backend)

```
attendance-backend/
├── app.py              Main Flask app — all API routes here
├── requirements.txt    Python dependencies
├── attendance.db       Auto-created SQLite database (after first run)
└── README_BACKEND.md   This file
```

## 6. Database tables (auto-created)

- **students** — id, name, roll_no, class_name, face_encoding (128-number face signature)
- **attendance** — id, student_id, date, time, status
- **teachers** — id, email, password (demo login only)

## Common issues

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: face_recognition` | dlib install aagala — see step 1 warnings above |
| CORS error in browser console | Make sure `flask-cors` installed and `CORS(app)` line is in app.py (already added) |
| "No face detected" always | Better lighting, face fully in frame, camera not too far |
| Same student marked twice | Already handled — one attendance row per student per day |
