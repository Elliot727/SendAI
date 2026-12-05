from __future__ import annotations

from io import BytesIO

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from server.app import app
from sendai.types import Climber, ConfirmedHold, Hold


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def wall_bgr() -> np.ndarray:
    return np.full((240, 180, 3), 40, dtype=np.uint8)


@pytest.fixture
def wall_png(wall_bgr: np.ndarray) -> bytes:
    ok, encoded = cv2.imencode(".png", wall_bgr)
    assert ok
    return encoded.tobytes()


@pytest.fixture
def gym_wall_bgr() -> np.ndarray:
    """Plywood-ish wall with two red holds and one blue hold for the detect PR."""
    image = np.full((240, 180, 3), (58, 62, 70), dtype=np.uint8)
    cv2.circle(image, (48, 190), 14, (36, 36, 210), -1)
    cv2.circle(image, (92, 120), 12, (36, 36, 210), -1)
    cv2.circle(image, (128, 36), 13, (210, 90, 40), -1)
    return image


@pytest.fixture
def gym_wall_png(gym_wall_bgr: np.ndarray) -> bytes:
    ok, encoded = cv2.imencode(".png", gym_wall_bgr)
    assert ok
    return encoded.tobytes()


@pytest.fixture
def climber() -> Climber:
    return Climber(height_cm=178.0, grade="6B+", ape_index_cm=4.0)


def hold(hold_id: str, x: float, y: float, role: str) -> ConfirmedHold:
    return ConfirmedHold(
        hold=Hold(
            id=hold_id,
            cx=x,
            cy=y,
            radius=12.0,
            hue=0.0,
            cluster_id="manual",
            bbox=(x - 12, y - 12, 24, 24),
        ),
        role=role,  # type: ignore[arg-type]
    )


def jpeg_bytes(size: tuple[int, int], *, orientation: int | None = None, color: tuple[int, int, int] = (40, 40, 40)) -> bytes:
    image = Image.new("RGB", size, color)
    buffer = BytesIO()
    if orientation is None:
        image.save(buffer, format="JPEG", quality=95)
    else:
        exif = image.getexif()
        exif[0x0112] = orientation
        image.save(buffer, format="JPEG", quality=95, exif=exif)
    return buffer.getvalue()
