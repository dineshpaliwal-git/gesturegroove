import { GestureController } from "./gestures.js";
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
const labelSelect = document.getElementById("labelSelect");
const recordBtn = document.getElementById("recordBtn");
const collectStatus = document.getElementById("collectStatus");
const datasetCounts = document.getElementById("datasetCounts");
const spotifyStatus = document.getElementById("spotifyStatus");
const spotifyLoginLink = document.getElementById("spotifyLoginLink");
const trackText = document.getElementById("trackText");
const spotifyMessage = document.getElementById("spotifyMessage");
const playbackButtons = document.querySelectorAll(".playback button");
const drawingUtils = new DrawingUtils(ctx);
const gestureToggle = document.getElementById("gestureToggle");
const holdStatus = document.getElementById("holdStatus");
const lastAction = document.getElementById("lastAction");

let stream = null;
let handLandmarker = null;
let animationId = null;
let lastVideoTime = -1;
let latestLandmarks = null;
const PREDICT_URL = "/predict";
const SEND_INTERVAL_MS = 100;
let lastSendTime = 0;
let requestInFlight = false;
const latencies = [];
const COLLECT_URL = "/collect";
const TAKE_SIZE = 150;
const COUNTDOWN_SECONDS = 3;
let isRecording = false;
let isCountingDown = false;
let takeCount = 0;
let currentTakeId = "";
let currentLabel = "";
let countdownTimer = null;

const gestureController = new GestureController({
  onAction: (action, gesture) => {
    lastAction.textContent = "Last action: " + gesture + " -> " + action;
    sendControl(action, gesture);
  },
  onStatus: (text) => {
    holdStatus.textContent = text;
  },
});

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
    recordBtn.disabled = false;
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
  gestureController.setEnabled(gestureToggle.checked);
  endRecording("Not recording");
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

function recordLatency(ms) {
  latencies.push(ms);
  if (latencies.length > 30) {
    latencies.shift();
  }
}

function averageLatency() {
  if (latencies.length === 0) {
    return 0;
  }
  const total = latencies.reduce((sum, value) => sum + value, 0);
  return Math.round(total / latencies.length);
}
async function sendLandmarks(landmarks) {
  requestInFlight = true;
  try {
    const startedAt = performance.now();
    const response = await fetch(PREDICT_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ landmarks: landmarks }),
    });

    if (!response.ok) {
      throw new Error("Server returned " + response.status);
    }

    const data = await response.json();
    recordLatency(performance.now() - startedAt);
    gestureText.textContent =
      data.gesture + " (" + data.confidence.toFixed(2) + ")";
    gestureController.handlePrediction(
      data.gesture,
      data.confidence,
      performance.now(),
    );
    const scores = data.metadata.scores || {};
    const scoreText = Object.entries(scores)
      .map(([label, p]) => label + " " + p.toFixed(2))
      .join(" | ");
    debugText.textContent =
      (scoreText || "Model not loaded") + "  |  avg " + averageLatency() + " ms";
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
  if (isRecording) {
    sendSample(latestLandmarks);
  } else {
    sendLandmarks(latestLandmarks);
  }
}
async function loadStats() {
  try {
    const response = await fetch("/dataset/stats");
    const data = await response.json();
    const parts = Object.entries(data.counts).map(
      ([label, count]) => label + ": " + count,
    );
    datasetCounts.textContent =
      parts.join(" | ") + "  (total " + data.total + ")";
  } catch (error) {
    console.error("Stats error:", error);
    datasetCounts.textContent = "Could not load dataset counts";
  }
}

function endRecording(message) {
  clearInterval(countdownTimer);
  isCountingDown = false;
  isRecording = false;
  labelSelect.disabled = false;
  recordBtn.disabled = !stream;
  collectStatus.textContent = message;
  loadStats();
}

function startRecording() {
  if (!stream || isRecording || isCountingDown) {
    return;
  }
  currentLabel = labelSelect.value;
  currentTakeId = "take_" + Date.now();
  takeCount = 0;
  isCountingDown = true;
  recordBtn.disabled = true;
  labelSelect.disabled = true;

  let secondsLeft = COUNTDOWN_SECONDS;
  collectStatus.textContent = "Get ready: " + secondsLeft;
  countdownTimer = setInterval(() => {
    secondsLeft -= 1;
    if (secondsLeft > 0) {
      collectStatus.textContent = "Get ready: " + secondsLeft;
    } else {
      clearInterval(countdownTimer);
      isCountingDown = false;
      isRecording = true;
      collectStatus.textContent =
        "Recording " + currentLabel + ": 0 / " + TAKE_SIZE;
    }
  }, 1000);
}

async function sendSample(landmarks) {
  requestInFlight = true;
  try {
    const response = await fetch(COLLECT_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        label: currentLabel,
        take_id: currentTakeId,
        landmarks: landmarks,
      }),
    });

    if (!response.ok) {
      throw new Error("Server returned " + response.status);
    }

    takeCount += 1;
    if (takeCount >= TAKE_SIZE) {
      endRecording(
        "Take finished: " + TAKE_SIZE + " samples of " + currentLabel,
      );
    } else {
      collectStatus.textContent =
        "Recording " + currentLabel + ": " + takeCount + " / " + TAKE_SIZE;
    }
  } catch (error) {
    console.error("Collect error:", error);
    endRecording("Could not save sample, recording stopped");
  } finally {
    requestInFlight = false;
  }
}

async function loadAuthStatus() {
  try {
    const response = await fetch("/auth/status");
    const data = await response.json();
    if (data.logged_in) {
      spotifyStatus.textContent =
        "Spotify connected" +
        (data.display_name ? " as " + data.display_name : "");
      spotifyLoginLink.hidden = true;
      setPlaybackEnabled(true);
      refreshNowPlaying();
    } else {
      spotifyStatus.textContent = "Spotify not connected";
      spotifyLoginLink.hidden = false;
      setPlaybackEnabled(false);
    }
  } catch (error) {
    console.error("Auth status error:", error);
    spotifyStatus.textContent = "Could not check Spotify status";
  }
}

function setPlaybackEnabled(enabled) {
  playbackButtons.forEach((button) => {
    button.disabled = !enabled;
  });
}

async function refreshNowPlaying() {
  try {
    const response = await fetch("/current-track");
    if (!response.ok) {
      return;
    }
    const data = await response.json();
    trackText.textContent = data.track || "Nothing playing";
  } catch (error) {
    console.error("Now playing error:", error);
  }
}

async function sendControl(action, gesture) {
  try {
    const response = await fetch("/control", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ gesture: gesture, action: action }),
    });
    const data = await response.json();

    if (!response.ok) {
      spotifyMessage.textContent = data.detail || "Spotify error";
      return;
    }
    spotifyMessage.textContent = "";
    trackText.textContent = data.current_track || "Nothing playing";
  } catch (error) {
    console.error("Control error:", error);
    spotifyMessage.textContent = "Could not reach the server";
  }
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
    if (!isRecording) {
      gestureController.handleHandSample(latestLandmarks, performance.now());
    }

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
    gestureController.handleHandLost(performance.now());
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
recordBtn.addEventListener("click", startRecording);
loadStats();
loadAuthStatus();
playbackButtons.forEach((button) => {
  button.addEventListener("click", () =>
    sendControl(button.dataset.action, "button"),
  );
});

setInterval(refreshNowPlaying, 5000);

gestureToggle.addEventListener("change", () => {
  gestureController.setEnabled(gestureToggle.checked);
});

gestureController.setEnabled(gestureToggle.checked);
