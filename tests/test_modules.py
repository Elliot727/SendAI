from __future__ import annotations

import numpy as np
import pytest

import sendai.coach as coach
import sendai.detect as detect
import sendai.geometry as geometry
import sendai.pipeline as pipeline
import sendai.sequence as sequence
from sendai.detect import (
    MSG_HEIC,
    MSG_TOO_SMALL,
    MSG_UNREADABLE,
    UnsupportedImageError,
    cap_long_edge,
    decode_image,
    detect_holds,
)
from sendai.types import LONG_EDGE_PX, OPENCV_HUE_MAX, OPENCV_HUE_MIN
from tests.conftest import jpeg_bytes


def test_pipeline_modules_import() -> None:
    assert detect.__name__ == "sendai.detect"
    assert sequence.__name__ == "sendai.sequence"
    assert coach.__name__ == "sendai.coach"
    assert geometry.__name__ == "sendai.geometry"
    assert pipeline.__name__ == "sendai.pipeline"


def test_hue_range_is_opencv_hsv() -> None:
    assert OPENCV_HUE_MIN == 0.0
    assert OPENCV_HUE_MAX == 179.0
    assert LONG_EDGE_PX == 1600


def test_detect_holds_returns_empty_on_blank_wall(wall_bgr: np.ndarray) -> None:
    result = detect_holds(wall_bgr)
    assert result.holds == ()
    assert result.clusters == ()
    assert result.image_width == 180
    assert result.image_height == 240


def test_detect_holds_gym_wall_reports_working_size(gym_wall_bgr: np.ndarray) -> None:
    """Working photo space only. Gym-wall blobs must be found, not frozen empty."""
    result = detect_holds(gym_wall_bgr)
    assert result.image_width == 180
    assert result.image_height == 240
    assert len(result.holds) >= 3
    planted = ((48, 190), (92, 120), (128, 36))
    for cx, cy in planted:
        assert any(((hold.cx - cx) ** 2 + (hold.cy - cy) ** 2) ** 0.5 < 20 for hold in result.holds)
    for hold in result.holds:
        assert not hasattr(hold, "role")
        assert OPENCV_HUE_MIN <= hold.hue <= OPENCV_HUE_MAX


def test_detect_holds_rejects_too_small() -> None:
    tiny = np.zeros((4, 4, 3), dtype=np.uint8)
    with pytest.raises(ValueError, match=MSG_TOO_SMALL):
        detect_holds(tiny)


def test_detect_holds_rejects_non_uint8() -> None:
    image = np.zeros((40, 40, 3), dtype=np.float32)
    with pytest.raises(ValueError, match="uint8"):
        detect_holds(image)


def test_decode_image_round_trip(wall_png: bytes, wall_bgr: np.ndarray) -> None:
    image = decode_image(wall_png)
    assert image.shape == wall_bgr.shape
    assert image.dtype == np.uint8


def test_decode_image_rejects_garbage() -> None:
    with pytest.raises(ValueError, match="could not be read"):
        decode_image(b"not-an-image")
    assert "JPEG or PNG" in MSG_UNREADABLE


def test_decode_image_rejects_heic() -> None:
    payload = b"\x00\x00\x00\x18ftypheic" + b"\x00" * 64
    with pytest.raises(UnsupportedImageError, match="HEIC"):
        decode_image(payload)
    assert "JPEG or PNG" in MSG_HEIC


def test_decode_image_applies_exif_orientation() -> None:
    payload = jpeg_bytes((80, 40), orientation=6)
    image = decode_image(payload)
    height, width = image.shape[:2]
    assert width == 40
    assert height == 80


def test_decode_image_caps_long_edge() -> None:
    payload = jpeg_bytes((2000, 1000))
    image = decode_image(payload)
    height, width = image.shape[:2]
    assert max(height, width) == LONG_EDGE_PX
    assert width == 1600
    assert height == 800


def test_cap_long_edge_leaves_small_images() -> None:
    image = np.zeros((240, 180, 3), dtype=np.uint8)
    assert cap_long_edge(image).shape == image.shape
