from fastapi import FastAPI, HTTPException
from pathlib import Path
from fastapi.staticfiles import StaticFiles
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


app=FastAPI(title="GestureGroove API")

@app.get('/')
def root():
    return {"message":"GestureGroove API is running","status":"ok"}


@app.post("/predict",response_model=PredictResponse)
def  predict(request: PredictRequest):
    return{
        "gesture":"unknown",
        "confidence":0.0,
        "metadata":{
            "num_landmarks":len(request.landmarks),
            "model_loaded":False,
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