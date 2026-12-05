from __future__ import annotations

import pytest

from sendai.coach import describe_move, describe_sequence
from sendai.types import Move, ReachEnvelope, SequenceResult

ENVELOPE = ReachEnvelope(
    height_cm=178.0,
    wingspan_cm=182.0,
    max_reach_cm=91.0,
    comfortable_reach_cm=70.0,
    grade="6B+",
    grade_factor=0.96,
)


def _move(**overrides: object) -> Move:
    payload: dict = {
        "index": 2,
        "hold_id": "h2",
        "limb": "right_hand",
        "style": "static",
        "grip": "crimp",
        "from_hold_id": "h1",
        "distance_cm": 40.0,
    }
    payload.update(overrides)
    return Move(**payload)  # type: ignore[arg-type]


def test_start_hand_includes_style_and_leave_the_ground() -> None:
    copy = describe_move(
        _move(index=1, limb="left_hand", style="dyno", grip="jug", from_hold_id=None, distance_cm=0.0),
        ENVELOPE,
    )
    assert copy == (
        "Left hand on the jug to start. "
        "Set the shoulders before you leave the ground, and commit; this is a dyno."
    )


def test_start_foot_includes_style_without_leave_the_ground() -> None:
    copy = describe_move(
        _move(index=1, limb="left_foot", style="drop_knee", grip="volume", from_hold_id=None, distance_cm=0.0),
        ENVELOPE,
    )
    assert copy == "Left foot on the volume to start. Drop the knee and rotate through the hip."
    assert "leave the ground" not in copy


def test_non_start_includes_style() -> None:
    copy = describe_move(_move(), ENVELOPE)
    assert copy == "Right hand on the crimp. Stay compact and move static."


def test_full_reach_only_for_hands_and_style_is_a_clause() -> None:
    hand = describe_move(_move(distance_cm=90.0, style="dyno"), ENVELOPE)
    assert hand == "Right hand on the crimp. It is at full reach — commit; this is a dyno."
    foot = describe_move(_move(limb="left_foot", grip="volume", distance_cm=90.0), ENVELOPE)
    assert foot == "Left foot on the volume. Stay compact and move static."
    assert "full reach" not in foot


def test_match_does_not_take_on_the() -> None:
    copy = describe_move(_move(limb="match", grip="jug"), ENVELOPE)
    assert copy == "Match the jug. Stay compact and move static."
    assert "Match on the" not in copy


def test_describe_sequence_fills_copy() -> None:
    sequence = SequenceResult(
        moves=(_move(),),
        start_hold_ids=("h1",),
        finish_hold_id="h2",
    )
    annotated = describe_sequence(sequence, ENVELOPE)
    assert annotated[0].copy == "Right hand on the crimp. Stay compact and move static."


def test_empty_reach_raises() -> None:
    empty = ReachEnvelope(
        height_cm=0.0,
        wingspan_cm=0.0,
        max_reach_cm=0.0,
        comfortable_reach_cm=0.0,
        grade="6A",
        grade_factor=1.0,
    )
    with pytest.raises(ValueError, match="reach envelope is empty"):
        describe_move(_move(), empty)
