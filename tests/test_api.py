from __future__ import annotations

from sendai.pipeline import MIN_FINISHES, MIN_STARTS


def test_health(client) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_detect_endpoint(client, wall_png: bytes) -> None:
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


def test_detect_rejects_non_image(client) -> None:
    response = client.post(
        "/api/detect",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert response.status_code == 415


def test_plan_endpoint_empty_sequence(client) -> None:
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
    assert body["moves"] == []
    assert body["start_hold_ids"] == ["s1", "s2"]
    assert body["finish_hold_id"] == "f1"
    assert body["scale"]["source"] == "cue"
    assert body["envelope"]["wingspan_cm"] == 182
    assert MIN_STARTS == 2
    assert MIN_FINISHES == 1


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
