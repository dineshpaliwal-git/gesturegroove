import numpy as np


def normalize_landmarks(points):
    """Turn raw MediaPipe landmarks into position- and size-independent features.

    Accepts one hand (21, 3), a flat row (63,), or many hands (n, 21, 3).
    Returns an array of shape (n, 63).
    """
    points = np.asarray(points, dtype=float).reshape(-1, 21, 3)

    # 1. Move the wrist (landmark 0) to the origin
    shifted = points - points[:, 0:1, :]

    # 2. Scale by the wrist-to-middle-finger-knuckle distance (landmark 9)
    scale = np.linalg.norm(shifted[:, 9, :], axis=1)
    scale = np.maximum(scale, 1e-6)
    scaled = shifted / scale[:, None, None]

    return scaled.reshape(len(scaled), 63)