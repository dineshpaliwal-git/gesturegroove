import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app import predictor,spotify_auth,spotify_player

from app.dataset import GESTURE_LABELS, append_sample, get_counts
from app.schemas import (
    AuthStatus,
    CollectRequest,
    CollectResponse,
    ControlRequest,
    ControlResponse,
    DatasetStats,
    NowPlaying,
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

@app.post("/control", response_model=ControlResponse)
def control(request: ControlRequest):
    try:
        spotify_player.perform_action(request.action)
        time.sleep(0.5)
        track = spotify_player.get_now_playing()["track"]
    except spotify_player.SpotifyError as e:
        raise HTTPException(status_code=e.status, detail=e.message)
    return {"status": "ok", "current_track": track}

@app.get("/current-track", response_model=NowPlaying)
def current_track():
    try:
        return spotify_player.get_now_playing()
    except spotify_player.SpotifyError as e:
        raise HTTPException(status_code=e.status, detail=e.message)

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


@app.get("/login")
def login():
    if not spotify_auth.is_configured():
        raise HTTPException(
            status_code=500,
            detail="Spotify credentials are missing. Check backend/.env",
        )
    return RedirectResponse(spotify_auth.build_login_url())


@app.get("/callback")
def callback(
    code: Optional[str] = None,
    state: Optional[str] = None,
    error: Optional[str] = None,
):
    if error or not code or not state:
        raise HTTPException(
            status_code=400,
            detail="Spotify login failed: " + (error or "missing code"),
        )
    try:
        spotify_auth.exchange_code(code, state)
    except ValueError:
        raise HTTPException(
            status_code=400, detail="Invalid state. Please log in again."
        )
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))
    return RedirectResponse("/app/")


@app.get("/auth/status", response_model=AuthStatus)
def auth_status():
    token = spotify_auth.get_access_token()
    if token is None:
        return {"logged_in": False}

    profile = spotify_auth.get_profile(token)
    return {
        "logged_in": True,
        "display_name": profile.get("display_name"),
        "product": profile.get("product"),
    }


FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
app.mount("/app", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")