from __future__ import annotations

from typing import cast

import pytest

from sendai.coach import describe_move, describe_sequence
from sendai.types import Grip, Limb, Move, ReachEnvelope, SequenceResult, Style


def _envelope(**overrides: float | str) -> ReachEnvelope:
    values: dict[str, float | str] = {
        "height_cm": 178.0,
        "wingspan_cm": 182.0,
        "max_reach_cm": 91.0,
        "comfortable_reach_cm": 70.0,
        "grade": "6B+",
        "grade_factor": 0.96,
    }
    values.update(overrides)
    return ReachEnvelope(
        height_cm=float(values["height_cm"]),
        wingspan_cm=float(values["wingspan_cm"]),
        max_reach_cm=float(values["max_reach_cm"]),
        comfortable_reach_cm=float(values["comfortable_reach_cm"]),
        grade=str(values["grade"]),
        grade_factor=float(values["grade_factor"]),
    )


def _move(
    index: int = 2,
    hold_id: str = "h2",
    limb: Limb = "right_hand",
    style: Style = "static",
    grip: Grip = "jug",
    from_hold_id: str | None = "h1",
    distance_cm: float = 40.0,
) -> Move:
    return Move(
        index=index,
        hold_id=hold_id,
        limb=limb,
        style=style,
        grip=grip,
        from_hold_id=from_hold_id,
        distance_cm=distance_cm,
    )


ENV = _envelope()


def test_start_copy_on_the_grip_includes_style_and_does_not_leave_the_ground() -> None:
    copy = describe_move(_move(index=1, limb="left_hand", from_hold_id=None), ENV)
    assert copy == "Left hand on the jug to start. Smear and stay tight."
    assert "leave the ground" not in copy.lower()


def test_non_start_uses_to_the_grip() -> None:
    copy = describe_move(_move(), ENV)
    assert copy == "Right hand to the jug. Smear and stay tight."
    assert "to start" not in copy.lower()
    assert "rock-over" not in copy.lower()
    assert "heel" not in copy.lower()


def test_match_the_jug_not_on_the_jug() -> None:
    copy = describe_move(_move(limb="match", style="static", grip="jug"), ENV)
    assert copy == "Match the jug. Smear and stay tight."
    assert "Match on" not in copy
    assert "Match to" not in copy


def test_match_can_be_full_reach() -> None:
    copy = describe_move(
        _move(limb="match", style="static", grip="jug", distance_cm=80.0),
        ENV,
    )
    assert copy == "Match the jug at full reach. Smear and stay tight."


def test_describe_sequence_fills_copy() -> None:
    first = _move(index=1, limb="left_hand", from_hold_id=None, distance_cm=0.0)
    second = _move(index=2, limb="right_hand", style="dyno", distance_cm=80.0)
    sequence = SequenceResult(
        moves=(first, second),
        start_hold_ids=("h2",),
        finish_hold_id=None,
    )
    filled = describe_sequence(sequence, ENV)
    assert filled[0].copy == describe_move(first, ENV)
    assert filled[1].copy == describe_move(second, ENV)
    assert filled[0].copy != ""
    assert filled[1].copy != ""


def test_empty_max_reach_raises() -> None:
    with pytest.raises(ValueError, match="empty"):
        describe_move(_move(), _envelope(max_reach_cm=0.0))


def test_full_reach_only_for_hands_and_match() -> None:
    hand = describe_move(
        _move(limb="left_hand", style="lock_off", grip="crimp", distance_cm=80.0),
        ENV,
    )
    foot = describe_move(
        _move(limb="left_foot", style="lock_off", grip="edge", distance_cm=80.0),
        ENV,
    )
    assert hand == "Left hand to the crimp at full reach. Lock off."
    assert foot == "Left foot to the edge. Lock off."
    assert "full reach" not in foot


def test_drop_knee_is_spotting_not_a_label() -> None:
    copy = describe_move(
        _move(limb="left_hand", style="drop_knee", grip="crimp"),
        ENV,
    )
    assert copy == "Drop the right knee. Left hand to the crimp."
    assert "drop-knee" not in copy.lower()
    assert "drop_knee" not in copy


def test_dyno_commit_sentence() -> None:
    copy = describe_move(_move(style="dyno", grip="jug", distance_cm=80.0), ENV)
    assert copy == "Dyno right hand to the jug at full reach. Commit."
    assert "leave the ground" not in copy.lower()


def test_heel_hook_uses_the_moving_limb_not_a_leftover_foot() -> None:
    hooked = describe_move(
        _move(limb="left_foot", style="heel_hook", grip="volume"),
        ENV,
    )
    static_hand = describe_move(
        _move(limb="right_hand", style="static", grip="jug"),
        ENV,
    )
    assert hooked == "Heel-hook the volume. Left foot."
    assert static_hand == "Right hand to the jug. Smear and stay tight."
    assert "heel" not in static_hand.lower()


def test_two_foot_static_smears_not_rock_over() -> None:
    copy = describe_move(_move(style="static"), ENV)
    assert "Smear" in copy
    assert "rock-over" not in copy.lower()
    assert "Rock over" not in copy


def test_grip_words_pinch_sloper_edge_pocket() -> None:
    pinch = describe_move(_move(grip="pinch"), ENV)
    sloper = describe_move(_move(grip="sloper"), ENV)
    edge = describe_move(_move(grip="edge"), ENV)
    pocket = describe_move(_move(grip="pocket"), ENV)
    assert pinch == "Right hand to the pinch. Smear and stay tight."
    assert sloper == "Right hand to the sloper. Smear and stay tight."
    assert edge == "Right hand to the edge. Smear and stay tight."
    assert pocket == "Right hand to the pocket. Smear and stay tight."


def test_flag_toe_hook_mantle() -> None:
    flag = describe_move(_move(style="flag"), ENV)
    toe = describe_move(_move(limb="right_foot", style="toe_hook", grip="pocket"), ENV)
    mantle = describe_move(_move(limb="left_hand", style="mantle", grip="volume"), ENV)
    assert flag == "Right hand to the jug. Flag the free leg."
    assert toe == "Toe-hook the pocket. Right foot."
    assert mantle == "Mantle the volume. Left hand."


def test_unknown_style_does_not_become_mantle() -> None:
    move = _move(style=cast(Style, "barn_door"))
    with pytest.raises(ValueError, match="unknown style"):
        describe_move(move, ENV)


def test_distance_cm_is_up_the_wall_not_image_cy() -> None:
    short = describe_move(
        _move(limb="right_hand", style="lock_off", grip="edge", distance_cm=20.0),
        ENV,
    )
    long = describe_move(
        _move(limb="right_hand", style="lock_off", grip="edge", distance_cm=80.0),
        ENV,
    )
    assert short == "Right hand to the edge. Lock off."
    assert long == "Right hand to the edge at full reach. Lock off."


def test_describe_sequence_empty() -> None:
    sequence = SequenceResult(moves=(), start_hold_ids=(), finish_hold_id=None)
    assert describe_sequence(sequence, ENV) == ()
