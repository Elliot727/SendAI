from __future__ import annotations

import pytest

from sendai.pipeline import PlanError, detect, plan
from sendai.sequence import SearchBudgetExceeded, plan_sequence
from tests.conftest import hold


def test_detect_pipeline_empty_holds(wall_bgr) -> None:
    result = detect(wall_bgr)
    assert result.holds == ()
    assert result.image_width == 180


def test_plan_requires_a_start_and_finish(climber) -> None:
    with pytest.raises(PlanError, match="start hold"):
        plan([hold("b", 40, 20, "finish")], climber)
    with pytest.raises(PlanError, match="finish"):
        plan([hold("a", 10, 200, "start")], climber)


def test_plan_accepts_one_start_as_a_match(climber) -> None:
    result = plan(
        [hold("a", 10, 200, "start"), hold("b", 40, 20, "finish")],
        climber,
        cue_a=(0.0, 0.0),
        cue_b=(40.0, 0.0),
        cue_length_cm=12.0,
    )
    assert result.sequence.start_hold_ids == ("a",)
    assert result.sequence.finish_hold_id == "b"
    assert result.moves
    assert result.moves[-1].hold_id == "b"


def test_plan_maps_search_budget_to_plan_error(climber, monkeypatch) -> None:
    holds = [
        hold("s1", 40, 200, "start"),
        hold("s2", 80, 200, "start"),
        hold("f1", 55, 30, "finish"),
    ]

    def boom(*_args, **_kwargs):
        raise SearchBudgetExceeded("A* expanded 1 states without a goal")

    monkeypatch.setattr("sendai.pipeline.plan_sequence", boom)
    with pytest.raises(PlanError, match="beta in time"):
        plan(
            holds,
            climber,
            cue_a=(0.0, 0.0),
            cue_b=(40.0, 0.0),
            cue_length_cm=12.0,
        )


def test_plan_returns_sequence_with_scale(climber) -> None:
    holds = [
        hold("s1", 40, 200, "start"),
        hold("s2", 80, 200, "start"),
        hold("u1", 60, 120, "used"),
        hold("f1", 55, 30, "finish"),
    ]
    result = plan(
        holds,
        climber,
        cue_a=(0.0, 0.0),
        cue_b=(40.0, 0.0),
        cue_length_cm=12.0,
    )
    assert result.sequence.start_hold_ids == ("s1", "s2")
    assert result.sequence.finish_hold_id == "f1"
    assert result.moves
    assert result.moves[-1].hold_id == "f1"
    assert result.scale.source == "cue"
    assert result.envelope.height_cm == 178.0
    assert result.envelope.wingspan_cm == 182.0


def test_plan_sequence_reaches_finish(climber) -> None:
    from sendai.geometry import reach_envelope, resolve_scale

    holds = [
        hold("s1", 10, 100, "start"),
        hold("s2", 30, 100, "start"),
        hold("f1", 20, 10, "finish"),
    ]
    scale = resolve_scale(cue_a=(0, 0), cue_b=(10, 0), cue_length_cm=10)
    envelope = reach_envelope(climber)
    sequence = plan_sequence(holds, scale, envelope)
    assert sequence.start_hold_ids == ("s1", "s2")
    assert sequence.finish_hold_id == "f1"
    assert sequence.moves
    assert sequence.moves[-1].hold_id == "f1"
    assert sequence.moves[-1].limb in {"left_hand", "right_hand", "match"}
