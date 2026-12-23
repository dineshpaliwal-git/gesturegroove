from pathlib import Path
from typing import Dict, List, Tuple

import joblib
import numpy as np

from app.schemas import Landmark
from ml.features import normalize_landmarks

MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "gesture_model.joblib"

_bundle = None

def load_model() -> bool:
    global _bundle
    if not MODEL_PATH.exists():
        _bundle = None
        return False
    _bundle = joblib.load(MODEL_PATH)
    return True

def is_loaded() -> bool:
    return _bundle is not None

def predict(landmarks: List[Landmark]) -> Tuple[str, float, Dict[str, float]]:
    points = np.array([[p.x, p.y, p.z] for p in landmarks])
    features = normalize_landmarks(points)

    probabilities = _bundle["model"].predict_proba(features)[0]
    labels = _bundle["labels"]

    best = int(np.argmax(probabilities))
    scores = {label: round(float(p), 4) for label, p in zip(labels, probabilities)}
    return labels[best], float(probabilities[best]), scores