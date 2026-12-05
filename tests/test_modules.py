from __future__ import annotations

import numpy as np
import pytest

import sendai.coach as coach
import sendai.detect as detect
import sendai.geometry as geometry
import sendai.pipeline as pipeline
import sendai.sequence as sequence
from sendai.coach import describe_move
from sendai.detect import decode_image, detect_holds
from sendai.types import Move, ReachEnvelope


def test_pipeline_modules_import() -> None:
    assert detect.__name__ == "sendai.detect"
    assert sequence.__name__ == "sendai.sequence"
    assert coach.__name__ == "sendai.coach"
    assert geometry.__name__ == "sendai.geometry"
    assert pipeline.__name__ == "sendai.pipeline"


def test_detect_holds_returns_empty_on_blank_wall(wall_bgr: np.ndarray) -> None:
    result = detect_holds(wall_bgr)
    assert result.holds == ()
    assert result.clusters == ()
    assert result.image_width == 180
    assert result.image_height == 240


def test_decode_image_round_trip(wall_png: bytes, wall_bgr: np.ndarray) -> None:
    image = decode_image(wall_png)
    assert image.shape == wall_bgr.shape
    assert image.dtype == np.uint8


def test_decode_image_rejects_garbage() -> None:
    with pytest.raises(ValueError, match="unreadable"):
        decode_image(b"not-an-image")


def test_coach_templates_from_geometry_fields() -> None:
    envelope = ReachEnvelope(
        height_cm=178.0,
        wingspan_cm=182.0,
        max_reach_cm=91.0,
        comfortable_reach_cm=70.0,
        grade="6B+",
        grade_factor=0.96,
    )
    move = Move(
        index=1,
        hold_id="h1",
        limb="left_hand",
        style="static",
        grip="jug",
        from_hold_id=None,
        distance_cm=0.0,
    )
    copy = describe_move(move, envelope)
    assert "Left hand" in copy
    assert "jug" in copy
    assert "model" not in copy.lower()
    assert "llm" not in copy.lower()
