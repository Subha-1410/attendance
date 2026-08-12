let activeStream = null;

async function startCamera(videoEl) {
  try {
    activeStream = await navigator.mediaDevices.getUserMedia({
      video: { width: 480, height: 360, facingMode: "user" },
      audio: false,
    });
    videoEl.srcObject = activeStream;
    await videoEl.play();
    return true;
  } catch (err) {
    console.error("Camera error:", err);
    return false;
  }
}

function stopCamera() {
  if (activeStream) {
    activeStream.getTracks().forEach((track) => track.stop());
    activeStream = null;
  }
}

function captureFrame(videoEl, canvasEl) {
  const ctx = canvasEl.getContext("2d");
  canvasEl.width = videoEl.videoWidth;
  canvasEl.height = videoEl.videoHeight;
  ctx.drawImage(videoEl, 0, 0, canvasEl.width, canvasEl.height);
  return canvasEl.toDataURL("image/jpeg", 0.9);
}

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