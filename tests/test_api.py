from __future__ import annotations

import base64

import cv2
import numpy as np

from sendai.detect import MAX_DECODE_BYTES, MSG_HEIC, MSG_UNREADABLE
from sendai.pipeline import MIN_FINISHES, MIN_STARTS
from sendai.types import LONG_EDGE_PX
from server.app import HoldOut
from tests.conftest import jpeg_bytes


def _preview_bgr(body: dict) -> np.ndarray:
    raw = base64.b64decode(body["preview_jpeg"])
    image = cv2.imdecode(np.frombuffer(raw, dtype=np.uint8), cv2.IMREAD_COLOR)
    assert image is not None
    return image


def test_health(client) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_detect_blank_wall_stays_empty(client, wall_png: bytes) -> None:
    response = client.post(
        "/api/detect",
        files={"file": ("wall.png", wall_png, "image/png")},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["holds"] == []
    assert body["clusters"] == []
    assert body["image_width"] == 180
    assert body["image_height"] == 240
    preview = _preview_bgr(body)
    assert preview.shape[1] == 180
    assert preview.shape[0] == 240


def test_detect_coloured_wall_returns_photo_space(client, gym_wall_png: bytes) -> None:
    response = client.post(
        "/api/detect",
        files={"file": ("gym.png", gym_wall_png, "image/png")},
    )
    assert response.status_code == 200
    body = response.json()
    assert isinstance(body["holds"], list)
    assert isinstance(body["clusters"], list)
    assert body["image_width"] == 180
    assert body["image_height"] == 240
    preview = _preview_bgr(body)
    assert preview.shape[1] == body["image_width"]
    assert preview.shape[0] == body["image_height"]
    wall = preview[8, 8].astype(np.float32)
    assert body["holds"]
    for hold in body["holds"]:
        assert "role" not in hold
        assert 0 <= hold["cx"] <= body["image_width"]
        assert 0 <= hold["cy"] <= body["image_height"]
        pixel = preview[int(round(hold["cy"])), int(round(hold["cx"]))].astype(np.float32)
        assert float(np.linalg.norm(pixel - wall)) > 40


def test_detect_accepts_octet_stream_jpeg(client) -> None:
    payload = jpeg_bytes((80, 60))
    response = client.post(
        "/api/detect",
        files={"file": ("wall.jpg", payload, "application/octet-stream")},
    )
    assert response.status_code == 200
    assert response.json()["image_width"] == 80
    assert response.json()["image_height"] == 60


def test_detect_rejects_plain_text(client) -> None:
    response = client.post(
        "/api/detect",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert response.status_code == 415


def test_detect_rejects_heic_type(client) -> None:
    response = client.post(
        "/api/detect",
        files={"file": ("wall.heic", b"\x00\x00\x00\x18ftypheic" + b"\x00" * 32, "image/heic")},
    )
    assert response.status_code == 415
    assert response.json()["detail"] == MSG_HEIC


def test_detect_rejects_heic_bytes_as_octet_stream(client) -> None:
    payload = b"\x00\x00\x00\x18ftypheic" + b"\x00" * 64
    response = client.post(
        "/api/detect",
        files={"file": ("wall.bin", payload, "application/octet-stream")},
    )
    assert response.status_code == 415
    assert response.json()["detail"] == MSG_HEIC


def test_detect_image_garbage_is_400(client) -> None:
    response = client.post(
        "/api/detect",
        files={"file": ("wall.png", b"not-an-image", "image/png")},
    )
    assert response.status_code == 400
    assert response.json()["detail"] == MSG_UNREADABLE


def test_detect_empty_body_is_400(client) -> None:
    response = client.post(
        "/api/detect",
        files={"file": ("wall.png", b"", "image/png")},
    )
    assert response.status_code == 400


def test_detect_oversize_is_413(client) -> None:
    payload = b"\xff\xd8\xff" + b"x" * (MAX_DECODE_BYTES + 1)
    response = client.post(
        "/api/detect",
        files={"file": ("wall.jpg", payload, "image/jpeg")},
    )
    assert response.status_code == 413


def test_plan_endpoint_returns_sequence(client) -> None:
    payload = {
        "holds": [
            _hold("s1", 40, 200, "start"),
            _hold("s2", 90, 200, "start"),
            _hold("f1", 70, 40, "finish"),
        ],
        "climber": {
            "height_cm": 178,
            "grade": "6B+",
            "ape_index_cm": 4,
            "reach_as": "ape_index",
        },
        "scale": {
            "cue_a": [10, 10],
            "cue_b": [10, 50],
            "cue_length_cm": 40,
        },
    }
    response = client.post("/api/plan", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["moves"]
    assert body["moves"][-1]["hold_id"] == "f1"
    assert body["start_hold_ids"] == ["s1", "s2"]
    assert body["finish_hold_id"] == "f1"
    assert body["moves"][-1]["limb"] in {
        "left_hand",
        "right_hand",
        "match",
    }
    assert body["moves"][-1]["style"] in {
        "static",
        "dyno",
        "drop_knee",
        "heel_hook",
        "toe_hook",
        "lock_off",
        "flag",
        "mantle",
    }
    assert body["scale"]["source"] == "cue"
    assert body["envelope"]["wingspan_cm"] == 182
    assert MIN_STARTS == 1
    assert MIN_FINISHES == 1


def test_plan_endpoint_search_budget_is_422(client, monkeypatch) -> None:
    from sendai.sequence import SearchBudgetExceeded

    def boom(*_args, **_kwargs):
        raise SearchBudgetExceeded("A* expanded 1 states without a goal")

    monkeypatch.setattr("sendai.pipeline.plan_sequence", boom)
    payload = {
        "holds": [
            _hold("s1", 40, 200, "start"),
            _hold("s2", 90, 200, "start"),
            _hold("f1", 70, 40, "finish"),
        ],
        "climber": {"height_cm": 178, "grade": "6A"},
        "scale": {"cue_a": [0, 0], "cue_b": [10, 0], "cue_length_cm": 12},
    }
    response = client.post("/api/plan", json=payload)
    assert response.status_code == 422
    assert "beta in time" in response.json()["detail"]


def test_hold_out_has_no_role() -> None:
    dumped = HoldOut(
        id="h1",
        cx=10,
        cy=20,
        radius=8,
        hue=12,
        cluster_id="c1",
        bbox=(0, 0, 16, 16),
        contour=[],
    ).model_dump()
    assert "role" not in dumped


def test_detect_preview_is_long_edge_working_space(client) -> None:
    payload = jpeg_bytes((2000, 1200), color=(58, 62, 70))
    response = client.post(
        "/api/detect",
        files={"file": ("wall.jpg", payload, "image/jpeg")},
    )
    assert response.status_code == 200
    body = response.json()
    assert max(body["image_width"], body["image_height"]) == LONG_EDGE_PX
    preview = _preview_bgr(body)
    assert preview.shape[1] == body["image_width"]
    assert preview.shape[0] == body["image_height"]
    assert preview.shape != (1200, 2000, 3)


def test_detect_preview_follows_exif(client) -> None:
    payload = jpeg_bytes((80, 40), orientation=6)
    response = client.post(
        "/api/detect",
        files={"file": ("wall.jpg", payload, "image/jpeg")},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["image_width"] == 40
    assert body["image_height"] == 80
    preview = _preview_bgr(body)
    assert preview.shape[1] == 40
    assert preview.shape[0] == 80


def test_plan_endpoint_validates_starts(client) -> None:
    payload = {
        "holds": [_hold("f1", 70, 40, "finish")],
        "climber": {"height_cm": 178, "grade": "6A"},
        "scale": {"cue_a": [0, 0], "cue_b": [10, 0], "cue_length_cm": 12},
    }
    response = client.post("/api/plan", json=payload)
    assert response.status_code == 422
    assert "start" in response.json()["detail"]


def test_plan_endpoint_accepts_matched_start(client) -> None:
    payload = {
        "holds": [_hold("s1", 10, 200, "start"), _hold("f1", 40, 20, "finish")],
        "climber": {"height_cm": 178, "grade": "6A"},
        "scale": {"cue_a": [0, 0], "cue_b": [40, 0], "cue_length_cm": 12},
    }
    response = client.post("/api/plan", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["start_hold_ids"] == ["s1"]
    assert body["finish_hold_id"] == "f1"
    assert body["moves"]
    assert body["moves"][-1]["hold_id"] == "f1"


def _hold(hold_id: str, cx: float, cy: float, role: str) -> dict:
    return {
        "id": hold_id,
        "cx": cx,
        "cy": cy,
        "radius": 12,
        "hue": 0,
        "cluster_id": "manual",
        "role": role,
    }
