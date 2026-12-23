from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from app import predictor

from app.dataset import GESTURE_LABELS, append_sample, get_counts
from app.schemas import (
    CollectRequest,
    CollectResponse,
    ControlRequest,
    ControlResponse,
    DatasetStats,
    PredictRequest,
    PredictResponse,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if predictor.load_model():
        print("Gesture model loaded")
    else:
        print("WARNING: model file not found. Run: python -m ml.train")
    yield


app = FastAPI(title="GestureGroove API", lifespan=lifespan)

@app.get('/')
def root():
    return {"message":"GestureGroove API is running","status":"ok"}


@app.post("/predict", response_model=PredictResponse)
def predict(request: PredictRequest):
    num_landmarks = len(request.landmarks)

    if not predictor.is_loaded():
        return {
            "gesture": "unknown",
            "confidence": 0.0,
            "metadata": {"num_landmarks": num_landmarks, "model_loaded": False},
        }

    gesture, confidence, scores = predictor.predict(request.landmarks)
    return {
        "gesture": gesture,
        "confidence": confidence,
        "metadata": {
            "num_landmarks": num_landmarks,
            "model_loaded": True,
            "scores": scores,
        },
    }

@app.post("/control",response_model=ControlResponse)
def control(request:ControlRequest):
    return {"status":"received","current_track":None}

@app.post("/collect", response_model=CollectResponse)
def collect(request: CollectRequest):
    if request.label not in GESTURE_LABELS:
        raise HTTPException(status_code=400, detail="Unknown label: " + request.label)
    append_sample(request.label, request.take_id, request.landmarks)
    return {"status": "saved"}

@app.get("/dataset/stats", response_model=DatasetStats)
def dataset_stats():
    counts = get_counts()
    return {"total": sum(counts.values()), "counts": counts}


FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
app.mount("/app", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")