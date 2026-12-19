from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def home():
    return {
        "message": "GestureGroove API is running",
        "status": "ok"
    }