# GestureGroove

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

## Spotify Setup

Follow these steps to connect your Spotify account:

1. Go to the [Spotify Developer Dashboard](https://developer.spotify.com/dashboard).
2. Create a new app.
3. In the app settings, add the following Redirect URI:

   `http://127.0.0.1:8000/callback`

4. Copy the environment example file:

   ```bash
   cp backend/.env.example backend/.env
   ```

5. Open `backend/.env` and fill in your Spotify credentials:

   ```env
   SPOTIFY_CLIENT_ID=your_client_id
   SPOTIFY_CLIENT_SECRET=your_client_secret
   ```

6. Save the file and start the application.
7. Open the app in your browser and click **Connect Spotify**.
8. Log in to your Spotify account and authorize the application.

**Note:** Never commit or share your `backend/.env` file. Keep your Client ID and Client Secret private. Use placeholder values only in documentation.

> **Note:** Before using GestureGroove, open Spotify on any device (desktop, mobile, or web player) and start playing a song. Spotify requires an active playback device to accept commands such as Play, Pause, Next, Previous, and Volume Control.


## Gestures

GestureGroove uses hand gestures to control Spotify playback in real time. The following gestures are supported:

| Hand Gesture | Spotify Action |
|---|---|
| Open Palm | Play / Pause |
| Thumbs Up 👍 | Like Current Track |
| Two Fingers ✌️ | Play Next Track |
| Swipe Left 👈 | Play Previous Track |
| Pinch 🤏 | Mute / Unmute |

### Gesture Detection Safeguards

To ensure reliable and accidental-action-free control, the system uses a confidence threshold, minimum hold time, cooldown period between actions, and a release rule that requires the hand to return to a neutral state before triggering the same gesture again.