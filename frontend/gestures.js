// ---- Settings you can tune ----
const CONFIDENCE_THRESHOLD = 0.85;
const STABLE_FRAMES = 5;
const RELEASE_FRAMES = 3;
const COOLDOWN_MS = 1500;
const HAND_LOST_MS = 500;

const MOTION_WINDOW_MS = 300;
const MOTION_THRESHOLD = 0.08;

const SWIPE_WINDOW_MS = 400;
const SWIPE_MIN_DISTANCE = 0.25;
const SWIPE_MAX_VERTICAL_RATIO = 0.6;
// The camera image is not mirrored, so moving your hand to YOUR left
// makes the raw x value grow. Change to -1 if the direction is reversed.
const SWIPE_LEFT_SIGN = 1;

const GESTURE_ACTIONS = {
  open_palm: "play_pause",
  thumbs_up: "like",
  two_fingers: "next",
  pinch: "mute_toggle",
};

export class GestureController {
  constructor({ onAction, onStatus }) {
    this.onAction = onAction;
    this.onStatus = onStatus;
    this.enabled = false;
    this.lastStatus = "";
    this.reset();
  }

  reset() {
    this.samples = [];
    this.candidate = null;
    this.candidateCount = 0;
    this.lockedGesture = null;
    this.releaseCount = 0;
    this.lastGesture = "none";
    this.lastActionTime = -Infinity;
    this.handLostSince = null;
  }

  setEnabled(enabled) {
    this.enabled = enabled;
    this.reset();
    this.setStatus(enabled ? "Show a gesture" : "Gesture control off");
  }

  setStatus(text) {
    if (text !== this.lastStatus) {
      this.lastStatus = text;
      this.onStatus(text);
    }
  }

  resetCandidate() {
    this.candidate = null;
    this.candidateCount = 0;
  }

  // Called for every video frame in which a hand is detected
  handleHandSample(landmarks, now) {
    if (!this.enabled) {
      return;
    }
    this.handLostSince = null;

    const wrist = landmarks[0];
    this.samples.push({ t: now, x: wrist.x, y: wrist.y });

    const oldest = now - Math.max(SWIPE_WINDOW_MS, MOTION_WINDOW_MS);
    while (this.samples.length > 0 && this.samples[0].t < oldest) {
      this.samples.shift();
    }

    this.checkSwipe(now);
  }

  // Called for every video frame in which no hand is detected
  handleHandLost(now) {
    if (!this.enabled) {
      return;
    }
    this.samples = [];
    this.resetCandidate();

    if (this.handLostSince === null) {
      this.handLostSince = now;
    }
    if (now - this.handLostSince >= HAND_LOST_MS) {
      this.lockedGesture = null;
      this.releaseCount = 0;
      this.lastGesture = "none";
      this.setStatus("Show a gesture");
    }
  }

  // Called each time the server returns a prediction
  handlePrediction(gesture, confidence, now) {
    if (!this.enabled) {
      return;
    }
    this.lastGesture = gesture;
    const action = GESTURE_ACTIONS[gesture];

    if (this.lockedGesture !== null) {
      if (gesture === this.lockedGesture) {
        this.releaseCount = 0;
      } else {
        this.releaseCount += 1;
        if (this.releaseCount >= RELEASE_FRAMES) {
          this.lockedGesture = null;
          this.releaseCount = 0;
        }
      }
      if (this.lockedGesture !== null) {
        this.resetCandidate();
        this.setStatus("Release the gesture to use it again");
        return;
      }
    }

    if (now - this.lastActionTime < COOLDOWN_MS) {
      this.resetCandidate();
      this.setStatus("Cooldown...");
      return;
    }

    if (!action || confidence < CONFIDENCE_THRESHOLD) {
      this.resetCandidate();
      this.setStatus("Show a gesture");
      return;
    }

    if (this.isMoving(now)) {
      this.resetCandidate();
      this.setStatus("Hold your hand still");
      return;
    }

    if (gesture === this.candidate) {
      this.candidateCount += 1;
    } else {
      this.candidate = gesture;
      this.candidateCount = 1;
    }
    this.setStatus(
      "Holding " + gesture + ": " + this.candidateCount + "/" + STABLE_FRAMES
    );

    if (this.candidateCount >= STABLE_FRAMES) {
      this.fire(action, gesture, now);
    }
  }

  isMoving(now) {
    const recent = this.samples.filter((s) => now - s.t <= MOTION_WINDOW_MS);
    if (recent.length < 2) {
      return false;
    }
    const xs = recent.map((s) => s.x);
    const ys = recent.map((s) => s.y);
    const spread = Math.hypot(
      Math.max(...xs) - Math.min(...xs),
      Math.max(...ys) - Math.min(...ys)
    );
    return spread > MOTION_THRESHOLD;
  }

  checkSwipe(now) {
    if (now - this.lastActionTime < COOLDOWN_MS) {
      return;
    }
    const recent = this.samples.filter((s) => now - s.t <= SWIPE_WINDOW_MS);
    if (recent.length < 4) {
      return;
    }

    const first = recent[0];
    const last = recent[recent.length - 1];
    const dx = (last.x - first.x) * SWIPE_LEFT_SIGN;
    const dy = Math.abs(last.y - first.y);

    if (dx >= SWIPE_MIN_DISTANCE && dy <= dx * SWIPE_MAX_VERTICAL_RATIO) {
      this.fire("previous", "swipe_left", now);
    }
  }

  fire(action, gesture, now) {
    this.lastActionTime = now;
    this.resetCandidate();
    this.samples = [];
    this.lockedGesture = GESTURE_ACTIONS[this.lastGesture]
      ? this.lastGesture
      : null;
    this.releaseCount = 0;
    this.onAction(action, gesture);
  }
}