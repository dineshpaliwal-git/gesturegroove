import numpy as np

from ml.features import normalize_landmarks


def test_output_shape():
    points = np.random.rand(21, 3)
    assert normalize_landmarks(points).shape == (1, 63)


def test_ignores_position_and_size():
    points = np.random.rand(21, 3)
    moved_and_scaled = points * 2 + 0.5
    assert np.allclose(
        normalize_landmarks(points), normalize_landmarks(moved_and_scaled)
    )


def test_wrist_is_the_origin():
    points = np.random.rand(21, 3)
    features = normalize_landmarks(points).reshape(21, 3)
    assert np.allclose(features[0], 0)