from fastapi import FastAPI
from pathlib import Path
from fastapi.staticfiles import StaticFiles

from app.schemas import(
    ControlRequest,
    ControlResponse,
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

FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
app.mount("/app", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")