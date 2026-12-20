const video = document.getElementById("webcam");
const startBtn = document.getElementById("startBtn");
const stopBtn = document.getElementById("stopBtn");
const cameraStatus = document.getElementById("cameraStatus");

let stream = null;

async function startCamera() {
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      video: { width: 640, height: 480 },
      audio: false,
    });
    video.srcObject = stream;
    startBtn.disabled = true;
    stopBtn.disabled = false;
    cameraStatus.textContent = "Camera is on";
  } catch (error) {
    console.error("Camera error:", error);
    cameraStatus.textContent = "Could not access camera: " + error.name;
  }
}

function stopCamera() {
  if (!stream) {
    return;
  }
  stream.getTracks().forEach((track) => track.stop());
  video.srcObject = null;
  stream = null;
  startBtn.disabled = false;
  stopBtn.disabled = true;
  cameraStatus.textContent = "Camera is off";
}

startBtn.addEventListener("click", startCamera);
stopBtn.addEventListener("click", stopCamera);
