from __future__ import annotations

import pytest

from sendai.geometry import (
    DEFAULT_HOLD_WIDTH_CM,
    distance_cm,
    grade_factor,
    reach_envelope,
    resolve_scale,
    typical_hold_width_px,
    wingspan_cm,
)
from sendai.types import Climber


def test_wingspan_from_ape_index() -> None:
    climber = Climber(height_cm=178.0, grade="6A", ape_index_cm=4.0)
    assert wingspan_cm(climber) == 182.0


def test_wingspan_from_wingspan() -> None:
    climber = Climber(
        height_cm=178.0,
        grade="6A",
        wingspan_cm=185.0,
        reach_as="wingspan",
    )
    assert wingspan_cm(climber) == 185.0


def test_reach_envelope_shrinks_with_grade() -> None:
    easy = reach_envelope(Climber(height_cm=175.0, grade="6A", ape_index_cm=0.0))
    hard = reach_envelope(Climber(height_cm=175.0, grade="7C", ape_index_cm=0.0))
    assert easy.max_reach_cm == hard.max_reach_cm == 175.0
    assert hard.comfortable_reach_cm < easy.comfortable_reach_cm
    assert grade_factor("6A") == pytest.approx(1.0)


def test_160cm_climber_max_reach_covers_a_metre() -> None:
    env = reach_envelope(Climber(height_cm=160.0, grade="6A", ape_index_cm=0.0))
    assert env.max_reach_cm >= 100.0
    assert env.max_reach_cm == pytest.approx(160.0)


def test_scale_from_cue() -> None:
    scale = resolve_scale(cue_a=(0.0, 0.0), cue_b=(100.0, 0.0), cue_length_cm=50.0)
    assert scale.source == "cue"
    assert scale.cm_per_px == pytest.approx(0.5)
    assert distance_cm((0.0, 0.0), (20.0, 0.0), scale) == pytest.approx(10.0)


def test_scale_from_hold_width() -> None:
    scale = resolve_scale(typical_hold_width_px=24.0)
    assert scale.source == "hold_width"
    assert scale.cm_per_px == pytest.approx(DEFAULT_HOLD_WIDTH_CM / 24.0)


def test_scale_requires_cue_or_holds() -> None:
    with pytest.raises(ValueError, match="scale cue"):
        resolve_scale()


def test_typical_hold_width_median() -> None:
    assert typical_hold_width_px([10.0, 12.0, 14.0]) == pytest.approx(24.0)
    assert typical_hold_width_px([]) is None
