import {
  HandLandmarker,
  FilesetResolver,
  DrawingUtils,
} from "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.21/vision_bundle.mjs";

const WASM_PATH =
  "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.21/wasm";
const MODEL_PATH = "models/hand_landmarker.task";

const video = document.getElementById("webcam");
const canvas = document.getElementById("overlay");
const ctx = canvas.getContext("2d");
const startBtn = document.getElementById("startBtn");
const stopBtn = document.getElementById("stopBtn");
const cameraStatus = document.getElementById("cameraStatus");
const modelStatus = document.getElementById("modelStatus");
const handStatus = document.getElementById("handStatus");
const gestureText = document.getElementById("gestureText");
const debugText = document.getElementById("debugText");

const drawingUtils = new DrawingUtils(ctx);

let stream = null;
let handLandmarker = null;
let animationId = null;
let lastVideoTime = -1;
let latestLandmarks = null;
const PREDICT_URL = "/predict";
const SEND_INTERVAL_MS = 100;
let lastSendTime = 0;
let requestInFlight = false;

async function loadModel() {
  startBtn.disabled = true;
  modelStatus.textContent = "Loading hand model...";
  try {
    const vision = await FilesetResolver.forVisionTasks(WASM_PATH);
    handLandmarker = await HandLandmarker.createFromOptions(vision, {
      baseOptions: { modelAssetPath: MODEL_PATH },
      runningMode: "VIDEO",
      numHands: 1,
    });
    modelStatus.textContent = "Hand model ready";
    startBtn.disabled = false;
  } catch (error) {
    console.error("Model error:", error);
    modelStatus.textContent = "Could not load hand model";
  }
}

async function startCamera() {
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      video: { width: 640, height: 480 },
      audio: false,
    });
    video.addEventListener("loadeddata", detectLoop, { once: true });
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
  cancelAnimationFrame(animationId);
  stream.getTracks().forEach((track) => track.stop());
  video.srcObject = null;
  stream = null;
  latestLandmarks = null;
  lastVideoTime = -1;
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  startBtn.disabled = false;
  stopBtn.disabled = true;
  cameraStatus.textContent = "Camera is off";
  handStatus.textContent = "No hand detected";
  gestureText.textContent = "None";
  debugText.textContent = "Waiting for a hand...";
}

async function sendLandmarks(landmarks) {
  requestInFlight = true;
  try {
    const response = await fetch(PREDICT_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ landmarks: landmarks }),
    });

    if (!response.ok) {
      throw new Error("Server returned " + response.status);
    }

    const data = await response.json();
    gestureText.textContent =
      data.gesture + " (" + data.confidence.toFixed(2) + ")";
    debugText.textContent =
      "Server received " + data.metadata.num_landmarks + " landmarks";
  } catch (error) {
    console.error("Predict error:", error);
    debugText.textContent = "Could not reach the server";
  } finally {
    requestInFlight = false;
  }
}

function maybeSendLandmarks() {
  const now = performance.now();
  if (
    !latestLandmarks ||
    requestInFlight ||
    now - lastSendTime < SEND_INTERVAL_MS
  ) {
    return;
  }
  lastSendTime = now;
  sendLandmarks(latestLandmarks);
}

function detectLoop() {
  if (!stream || !handLandmarker) {
    return;
  }

  if (canvas.width !== video.videoWidth) {
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
  }

  if (video.currentTime !== lastVideoTime) {
    lastVideoTime = video.currentTime;
    const result = handLandmarker.detectForVideo(video, performance.now());
    drawResult(result);
    maybeSendLandmarks();
  }

  animationId = requestAnimationFrame(detectLoop);
}

function drawResult(result) {
  ctx.clearRect(0, 0, canvas.width, canvas.height);

  if (result.landmarks.length > 0) {
    const hand = result.landmarks[0];
    latestLandmarks = hand.map((p) => ({ x: p.x, y: p.y, z: p.z }));

    drawingUtils.drawConnectors(hand, HandLandmarker.HAND_CONNECTIONS, {
      color: "#1db954",
      lineWidth: 3,
    });
    drawingUtils.drawLandmarks(hand, {
      color: "#ffffff",
      lineWidth: 1,
      radius: 3,
    });
    handStatus.textContent =
      "Hand detected (" + latestLandmarks.length + " landmarks)";
  } else {
    latestLandmarks = null;
    handStatus.textContent = "No hand detected";
    gestureText.textContent = "None";
    debugText.textContent = "Waiting for a hand...";
  }
}

document.addEventListener("keydown", (event) => {
  if (event.key.toLowerCase() === "l") {
    if (latestLandmarks) {
      console.table(latestLandmarks);
    } else {
      console.log("No hand detected right now");
    }
  }
});

startBtn.addEventListener("click", startCamera);
stopBtn.addEventListener("click", stopCamera);

loadModel();
