import json
import os
import secrets
import time
from pathlib import Path
from typing import Optional
from urllib.parse import urlencode

import requests
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_DIR / ".env")

CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID", "")
CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET", "")
REDIRECT_URI = os.getenv("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:8000/callback")

AUTH_URL = "https://accounts.spotify.com/authorize"
TOKEN_URL = "https://accounts.spotify.com/api/token"
API_URL = "https://api.spotify.com/v1"
SCOPES = " ".join(
    [
        "user-read-private",
        "user-read-playback-state",
        "user-modify-playback-state",
        "user-read-currently-playing",
        "user-library-modify",
    ]
)

TOKEN_FILE = BACKEND_DIR / "spotify.token"

_pending_states = set()


def is_configured() -> bool:
    return bool(CLIENT_ID and CLIENT_SECRET)


def build_login_url() -> str:
    state = secrets.token_urlsafe(16)
    _pending_states.add(state)
    params = {
        "client_id": CLIENT_ID,
        "response_type": "code",
        "redirect_uri": REDIRECT_URI,
        "scope": SCOPES,
        "state": state,
    }
    return AUTH_URL + "?" + urlencode(params)


def exchange_code(code: str, state: str) -> None:
    if state not in _pending_states:
        raise ValueError("Invalid state")
    _pending_states.discard(state)

    response = requests.post(
        TOKEN_URL,
        data={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": REDIRECT_URI,
        },
        auth=(CLIENT_ID, CLIENT_SECRET),
        timeout=10,
    )
    if response.status_code != 200:
        raise RuntimeError("Spotify rejected the login code")
    _save_tokens(response.json())


def _save_tokens(data: dict, old_refresh_token: Optional[str] = None) -> None:
    tokens = {
        "access_token": data["access_token"],
        "refresh_token": data.get("refresh_token", old_refresh_token),
        "expires_at": time.time() + data["expires_in"],
    }
    TOKEN_FILE.write_text(json.dumps(tokens))


def _load_tokens() -> Optional[dict]:
    if not TOKEN_FILE.exists():
        return None
    return json.loads(TOKEN_FILE.read_text())


def logout() -> None:
    TOKEN_FILE.unlink(missing_ok=True)


def get_access_token() -> Optional[str]:
    tokens = _load_tokens()
    if tokens is None:
        return None

    if time.time() > tokens["expires_at"] - 60:
        response = requests.post(
            TOKEN_URL,
            data={
                "grant_type": "refresh_token",
                "refresh_token": tokens["refresh_token"],
            },
            auth=(CLIENT_ID, CLIENT_SECRET),
            timeout=10,
        )
        if response.status_code != 200:
            logout()
            return None
        _save_tokens(response.json(), old_refresh_token=tokens["refresh_token"])
        tokens = _load_tokens()

    return tokens["access_token"]


def get_profile(token: str) -> dict:
    response = requests.get(
        API_URL + "/me",
        headers={"Authorization": "Bearer " + token},
        timeout=10,
    )
    if response.status_code != 200:
        return {}
    return response.json()