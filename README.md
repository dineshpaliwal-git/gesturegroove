#GestureGroove

AI gesture-controlled Spotify, using MediaPipe hand landmarks and a custom machine learning model.

## Setup

1. Clone the repository and open the project folder.
2. Create a virtual environment:

```
python -m venv .venv
```

3. Activate it (Windows PowerShell):

```
.venv\Scripts\Activate.ps1
```

4. Install the dependencies:

```
pip install -r requirements.txt
```

5. Download the MediaPipe hand model (from the project root):

```
mkdir frontend\models
Invoke-WebRequest -Uri "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task" -OutFile "frontend\models\hand_landmarker.task"
```

6. Train the model (from the backend folder):

```bash
cd backend
python -m ml.train


## Run the backend

```
cd backend
uvicorn app.main:app --reload
```

Then open http://127.0.0.1:8000/docs in your browser.

the web app is at http://127.0.0.1:8000/app/
