# FaceTrack Attendance — Frontend

Plain HTML/CSS/JS frontend for a face-recognition attendance system.
Framework-agnostic — works with Flask, Django, or Node/Express backend.

## Folder structure
```
attendance-frontend/
├── login.html          Teacher/admin login
├── register.html       Register a student (webcam capture)
├── attendance.html      Live camera scan + mark attendance
├── records.html          Attendance table with filters + CSV export
├── static/
│   ├── css/style.css
│   └── js/camera.js      Webcam helpers + backend hook functions
└── README.md
```

## How to run (frontend only, no backend yet)
Just open `login.html` in a browser, or right-click any `.html` file in
VS Code → **"Open with Live Server"** (install the *Live Server*
extension first). Opening via `file://` directly also works, except
webcam access needs `http://localhost` or `https://` in some browsers —
Live Server gives you that automatically.

## Where to plug in your backend
All backend calls are isolated in **`static/js/camera.js`** and inline
`<script>` blocks, clearly marked `BACKEND HOOK`. Right now they return
mock/fake data with a `setTimeout` so the UI works standalone. Replace
each one with a real `fetch()` call once your backend is ready.

### API endpoints your backend should expose

| Endpoint | Method | Body | Response |
|---|---|---|---|
| `/api/auth/login` | POST | `{ email, password }` | `{ success, token? }` |
| `/api/students/register` | POST | `{ name, roll_no, className, image (base64) }` | `{ success, message? }` |
| `/api/attendance/mark` | POST | `{ image (base64) }` | `{ success, name, roll_no, time }` or `{ success:false, message }` |
| `/api/attendance/records` | GET | `?date=YYYY-MM-DD` | `[{ name, roll_no, className, time, status }]` |

The `image` field sent from the browser is a base64 JPEG string like:
`data:image/jpeg;base64,/9j/4AAQSkZJRg...`
On the backend (Python example), decode it like this:

```python
import base64
from io import BytesIO
from PIL import Image

header, encoded = image_base64.split(",", 1)
img = Image.open(BytesIO(base64.b64decode(encoded)))
# pass `img` into face_recognition / OpenCV from here
```

## Notes
- No page-reload framework (React/Vue) is used — plain JS + fetch is
  enough for this project size and keeps it simple to explain in a viva/demo.
- `records.html` currently shows mock data (`MOCK_RECORDS`) — swap it
  for a `fetch("/api/attendance/records")` call once the backend is live.
- Design theme: dark "biometric scanner" look — camera views have a
  corner-bracket reticle + animated scan line for visual feedback while
  recognizing a face.
