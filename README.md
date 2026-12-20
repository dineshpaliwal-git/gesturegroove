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

## Run the backend

```
cd backend
uvicorn app.main:app --reload
```

Then open http://127.0.0.1:8000/docs in your browser.

the web app is at http://127.0.0.1:8000/app/