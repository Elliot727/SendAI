from __future__ import annotations

import pytest

from sendai.geometry import reach_envelope, resolve_scale
from sendai.sequence import SearchBudgetExceeded, _establish_starts, plan_sequence
from sendai.types import Climber, Style
from tests.conftest import hold

_CUE = dict(cue_a=(0.0, 0.0), cue_b=(100.0, 0.0), cue_length_cm=50.0)
_STYLES: set[Style] = {
    "static",
    "dyno",
    "drop_knee",
    "heel_hook",
    "toe_hook",
    "lock_off",
    "flag",
    "mantle",
}


def _scale():
    return resolve_scale(**_CUE)


def _env(height: float = 180.0, grade: str = "6A", ape: float = 0.0):
    return reach_envelope(Climber(height_cm=height, grade=grade, ape_index_cm=ape))


def test_two_distinct_starts_still_work() -> None:
    holds = [
        hold("s1", 0, 400, "start"),
        hold("s2", 40, 400, "start"),
        hold("u1", 20, 300, "used"),
        hold("u2", 24, 200, "used"),
        hold("f", 22, 80, "finish"),
    ]
    left, right, extra = _establish_starts(tuple(holds[:2]))
    assert left == "s1"
    assert right == "s2"
    assert extra == ()
    result = plan_sequence(holds, _scale(), _env())
    assert result.start_hold_ids == ("s1", "s2")
    visited = set(result.start_hold_ids) | {m.hold_id for m in result.moves}
    assert "s1" in visited and "s2" in visited
    assert result.moves[-1].hold_id == "f"
    assert result.moves[-1].limb in {"left_hand", "right_hand", "match"}


def test_one_start_opens_both_hands_as_a_match() -> None:
    holds = [
        hold("s1", 20, 400, "start"),
        hold("u1", 24, 280, "used"),
        hold("f", 22, 80, "finish"),
    ]
    left, right, extra = _establish_starts((holds[0],))
    assert left == right == "s1"
    assert extra == ()
    result = plan_sequence(holds, _scale(), _env())
    assert result.start_hold_ids == ("s1",)
    assert result.moves
    assert result.moves[0].from_hold_id == "s1"
    visited = set(result.start_hold_ids) | {m.hold_id for m in result.moves}
    assert "u1" in visited
    assert result.moves[-1].hold_id == "f"
    assert result.moves[-1].limb in {"left_hand", "right_hand", "match"}


def test_visits_every_confirmed_used_hold() -> None:
    holds = [
        hold("s1", 0, 400, "start"),
        hold("s2", 40, 400, "start"),
        hold("u1", 20, 300, "used"),
        hold("u2", 24, 200, "used"),
        hold("f", 22, 80, "finish"),
    ]
    result = plan_sequence(holds, _scale(), _env())
    visited = set(result.start_hold_ids) | {m.hold_id for m in result.moves}
    assert {"u1", "u2"} <= visited
    assert result.moves[-1].hold_id == "f"


def test_three_starts_are_all_established() -> None:
    holds = [
        hold("s1", 0, 400, "start"),
        hold("s2", 40, 400, "start"),
        hold("s3", 20, 350, "start"),
        hold("f", 22, 80, "finish"),
    ]
    result = plan_sequence(holds, _scale(), _env())
    assert set(result.start_hold_ids) == {"s1", "s2", "s3"}
    visited = set(result.start_hold_ids) | {m.hold_id for m in result.moves}
    assert {"s1", "s2", "s3"} <= visited
    assert result.moves[-1].hold_id == "f"


def test_off_holds_are_not_used() -> None:
    holds = [
        hold("s1", 0, 400, "start"),
        hold("s2", 40, 400, "start"),
        hold("trap", 20, 200, "off"),
        hold("f", 20, 80, "finish"),
    ]
    result = plan_sequence(holds, _scale(), _env())
    used_ids = {m.hold_id for m in result.moves} | {m.from_hold_id for m in result.moves}
    assert "trap" not in used_ids
    assert result.moves[-1].hold_id == "f"


def test_160cm_climber_sends_a_one_metre_6a_gap() -> None:
    holds = [
        hold("s1", 0, 400, "start"),
        hold("s2", 20, 400, "start"),
        hold("f", 10, 200, "finish"),
    ]
    result = plan_sequence(holds, _scale(), _env(height=160.0, grade="6A"))
    assert result.moves
    assert result.moves[-1].hold_id == "f"


def test_isolated_finish_returns_no_moves() -> None:
    holds = [
        hold("s1", 0, 400, "start"),
        hold("s2", 20, 400, "start"),
        hold("f", 10, 0, "finish"),
    ]
    result = plan_sequence(holds, _scale(), _env(height=160.0, grade="6A"))
    assert result.moves == ()
    assert result.finish_hold_id == "f"


def test_budget_exceeded_is_not_out_of_reach() -> None:
    holds = [
        hold("s1", 0, 400, "start"),
        hold("s2", 40, 400, "start"),
        hold("u1", 20, 300, "used"),
        hold("f", 22, 80, "finish"),
    ]
    with pytest.raises(SearchBudgetExceeded, match="states"):
        plan_sequence(holds, _scale(), _env(), state_budget=1)


def test_zero_starts_raise() -> None:
    holds = [
        hold("u1", 0, 400, "used"),
        hold("f", 0, 200, "finish"),
    ]
    with pytest.raises(ValueError, match="one start"):
        plan_sequence(holds, _scale(), _env())


def test_styles_are_snake_case_enums() -> None:
    holds = [
        hold("s1", 0, 400, "start"),
        hold("s2", 40, 400, "start"),
        hold("u1", 20, 300, "used"),
        hold("f", 22, 80, "finish"),
    ]
    result = plan_sequence(holds, _scale(), _env())
    for move in result.moves:
        assert move.style in _STYLES
        assert move.limb in {
            "left_hand",
            "right_hand",
            "left_foot",
            "right_foot",
            "match",
        }


def test_high_step_is_not_heel_hook() -> None:
    holds = [
        hold("s1", 80, 400, "start"),
        hold("s2", 120, 400, "start"),
        hold("step", 100, 320, "used"),
        hold("f", 100, 80, "finish"),
    ]
    result = plan_sequence(holds, _scale(), _env())
    for move in result.moves:
        if move.hold_id == "step" and move.limb in {"left_foot", "right_foot"}:
            assert move.style != "heel_hook"
