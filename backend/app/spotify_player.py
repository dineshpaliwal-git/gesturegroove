from typing import Optional

import requests

from app import spotify_auth

API_URL = spotify_auth.API_URL

_volume_before_mute: Optional[int] = None


class SpotifyError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


def _request(method: str, path: str, **kwargs):
    token = spotify_auth.get_access_token()
    if token is None:
        raise SpotifyError(401, "Not connected to Spotify. Click Connect Spotify.")

    try:
        response = requests.request(
            method,
            API_URL + path,
            headers={"Authorization": "Bearer " + token},
            timeout=10,
            **kwargs,
        )
    except requests.RequestException:
        raise SpotifyError(503, "Could not reach Spotify")

    if response.status_code in (200, 201, 202, 204):
        if response.status_code == 200 and response.content:
            try:
                return response.json()
            except ValueError:
                return None
        return None

    message = "Spotify error " + str(response.status_code)
    try:
        message = response.json()["error"]["message"]
    except (ValueError, KeyError, TypeError):
        pass
    if response.status_code == 429:
        message = "Spotify rate limit reached. Slow down."
    raise SpotifyError(response.status_code, message)


def get_playback() -> Optional[dict]:
    return _request("GET", "/me/player")


def _track_text(item: Optional[dict]) -> Optional[str]:
    if not item:
        return None
    artists = ", ".join(a["name"] for a in item.get("artists", []))
    return item["name"] + (" - " + artists if artists else "")


def get_now_playing() -> dict:
    state = get_playback()
    if not state:
        return {"is_playing": False, "track": None}
    return {
        "is_playing": bool(state.get("is_playing")),
        "track": _track_text(state.get("item")),
    }


def play_pause() -> None:
    state = get_playback()
    if state and state.get("is_playing"):
        _request("PUT", "/me/player/pause")
    else:
        _request("PUT", "/me/player/play")


def next_track() -> None:
    _request("POST", "/me/player/next")


def previous_track() -> None:
    _request("POST", "/me/player/previous")


def like_current_track() -> None:
    state = get_playback()
    item = state.get("item") if state else None
    if not item or not item.get("uri"):
        raise SpotifyError(404, "No track is playing to like")
    _request("PUT", "/me/library", params={"uris": item["uri"]})


def _set_volume(percent: int) -> None:
    _request("PUT", "/me/player/volume", params={"volume_percent": percent})


def toggle_mute() -> None:
    global _volume_before_mute

    state = get_playback()
    device = state.get("device") if state else None
    if not device:
        raise SpotifyError(404, "No active Spotify device found")
    if device.get("supports_volume") is False:
        raise SpotifyError(400, "This device does not support volume control")

    volume = device.get("volume_percent")
    if volume is None:
        raise SpotifyError(400, "Could not read the volume of this device")

    if volume > 0:
        _volume_before_mute = volume
        _set_volume(0)
    else:
        _set_volume(_volume_before_mute or 50)


def perform_action(action: str) -> None:
    handlers = {
        "play_pause": play_pause,
        "next": next_track,
        "previous": previous_track,
        "like": like_current_track,
        "mute_toggle": toggle_mute,
    }
    if action not in handlers:
        raise SpotifyError(400, "Unknown action: " + action)
    handlers[action]()