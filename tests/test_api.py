from __future__ import annotations

from sendai.detect import MAX_DECODE_BYTES, MSG_HEIC, MSG_UNREADABLE
from sendai.pipeline import MIN_FINISHES, MIN_STARTS
from tests.conftest import jpeg_bytes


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
    assert MIN_STARTS == 2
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


def test_plan_endpoint_validates_starts(client) -> None:
    payload = {
        "holds": [_hold("s1", 40, 200, "start"), _hold("f1", 70, 40, "finish")],
        "climber": {"height_cm": 178, "grade": "6A"},
        "scale": {"cue_a": [0, 0], "cue_b": [10, 0], "cue_length_cm": 12},
    }
    response = client.post("/api/plan", json=payload)
    assert response.status_code == 422
    assert "two start" in response.json()["detail"]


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
