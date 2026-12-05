from __future__ import annotations

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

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
