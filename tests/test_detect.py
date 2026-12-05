from __future__ import annotations

import sys

import numpy as np
import pytest

from sendai.detect import cap_long_edge, detect_holds
from sendai.types import LONG_EDGE_PX, OPENCV_HUE_MAX, OPENCV_HUE_MIN, ConfirmedHold, Hold
from tests.gym_wall import plywood, two_colour_wall


def _nearest(holds: tuple[Hold, ...], cx: float, cy: float, max_dist: float = 36.0) -> Hold | None:
    best = None
    best_d = max_dist
    for hold in holds:
        dist = ((hold.cx - cx) ** 2 + (hold.cy - cy) ** 2) ** 0.5
        if dist < best_d:
            best = hold
            best_d = dist
    return best


def _cluster_rgb_name(rgb: tuple[int, int, int]) -> str:
    r, g, b = rgb
    if r > 140 and r > g + 40 and r > b + 40:
        return "red"
    if g > 90 and r > 90 and b < 80:
        return "yellow"
    if b > r + 30 and b > g:
        return "blue"
    return "other"


def _assert_hue(value: float) -> None:
    assert OPENCV_HUE_MIN <= value <= OPENCV_HUE_MAX


def test_detects_planted_holds_and_keeps_photo_size():
    image, planted = two_colour_wall()
    result = detect_holds(image)
    assert result.image_width == image.shape[1]
    assert result.image_height == image.shape[0]
    found = sum(1 for item in planted if _nearest(result.holds, item.cx, item.cy) is not None)
    assert found >= len(planted) - 1
    assert len(result.holds) <= len(planted) + 3


def test_clusters_separate_red_yellow_and_blue():
    image, planted = two_colour_wall()
    result = detect_holds(image)
    by_name = {_cluster_rgb_name(cluster.rgb): cluster for cluster in result.clusters}
    assert {"red", "yellow", "blue"} <= set(by_name)
    for colour in ("red", "yellow", "blue"):
        cluster = by_name[colour]
        members = tuple(hold for hold in result.holds if hold.cluster_id == cluster.id)
        planted_of_colour = [item for item in planted if item.colour == colour]
        matched = sum(1 for item in planted_of_colour if _nearest(members, item.cx, item.cy) is not None)
        assert matched >= len(planted_of_colour) - 1
        assert cluster.hold_count == len(cluster.hold_ids) == len(members)
        _assert_hue(cluster.hue)


def test_detect_holds_do_not_carry_a_role():
    image, _ = two_colour_wall()
    result = detect_holds(image)
    assert result.holds
    for hold in result.holds:
        assert not hasattr(hold, "role")
        _assert_hue(hold.hue)
    confirmed = ConfirmedHold(hold=result.holds[0], role="off")
    assert confirmed.role == "off"
    assert confirmed.hold.id == result.holds[0].id


def test_blank_plywood_and_gray_fixture_are_empty():
    assert detect_holds(plywood(640, 960, seed=3)).holds == ()
    gray = np.full((240, 180, 3), 40, dtype=np.uint8)
    empty = detect_holds(gray)
    assert empty.holds == ()
    assert empty.clusters == ()
    assert empty.image_width == 180
    assert empty.image_height == 240


def test_skeleton_gym_wall_finds_three_holds(gym_wall_bgr: np.ndarray):
    planted = ((48, 190), (92, 120), (128, 36))
    result = detect_holds(gym_wall_bgr)
    assert result.image_width == 180
    assert result.image_height == 240
    assert len(result.holds) >= 3
    for cx, cy in planted:
        assert _nearest(result.holds, cx, cy, max_dist=20) is not None
    for hold in result.holds:
        assert not hasattr(hold, "role")
        _assert_hue(hold.hue)


def test_detect_holds_uses_long_edge_photo_space():
    image, planted = two_colour_wall(width=1600, height=2400, seed=11)
    prepared = cap_long_edge(image)
    result = detect_holds(image)
    assert result.image_width == prepared.shape[1]
    assert result.image_height == prepared.shape[0]
    assert max(result.image_width, result.image_height) == LONG_EDGE_PX
    scale = prepared.shape[0] / image.shape[0]
    red = [item for item in planted if item.colour == "red"]
    matched = sum(
        1
        for item in red
        if _nearest(result.holds, item.cx * scale, item.cy * scale, max_dist=40) is not None
    )
    assert matched >= len(red) - 1


def test_rejects_non_uint8_and_tiny_images():
    image, _ = two_colour_wall()
    with pytest.raises(ValueError, match="uint8"):
        detect_holds(image.astype(np.float32))
    with pytest.raises(ValueError, match="too small"):
        detect_holds(np.zeros((4, 4, 3), dtype=np.uint8))
    with pytest.raises(ValueError, match="shape"):
        detect_holds(np.zeros((32, 32), dtype=np.uint8))


def test_detect_does_not_load_model_stacks():
    forbidden = {
        "torch",
        "tensorflow",
        "keras",
        "onnx",
        "onnxruntime",
        "ultralytics",
        "openai",
        "anthropic",
        "google.generativeai",
    }
    assert forbidden.intersection(sys.modules) == set()
