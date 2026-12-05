"""Orchestrate detect → confirm → scale → sequence → coach."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from sendai.coach import describe_sequence
from sendai.detect import detect_holds
from sendai.geometry import reach_envelope, resolve_scale, typical_hold_width_px
from sendai.sequence import SearchBudgetExceeded, plan_sequence
from sendai.types import (
    Climber,
    ConfirmedHold,
    DetectionResult,
    PlanResult,
    Point,
)

MIN_STARTS = 2
MIN_FINISHES = 1


class PlanError(ValueError):
    """Climber-facing failure from validation or a search budget hit."""


def detect(image: np.ndarray) -> DetectionResult:
    return detect_holds(image)


def plan(
    holds: Sequence[ConfirmedHold],
    climber: Climber,
    *,
    cue_a: Point | None = None,
    cue_b: Point | None = None,
    cue_length_cm: float | None = None,
) -> PlanResult:
    in_play = tuple(item for item in holds if item.role != "off")
    starts = [item for item in in_play if item.role == "start"]
    finishes = [item for item in in_play if item.role == "finish"]
    if len(starts) < MIN_STARTS:
        raise PlanError("Mark two start holds.")
    if len(finishes) < MIN_FINISHES:
        raise PlanError("Mark a finish hold.")
    if climber.height_cm < 100 or climber.height_cm > 230:
        raise PlanError("Height must be between 100 and 230 cm.")

    width_px = typical_hold_width_px(item.hold.radius for item in in_play)
    try:
        scale = resolve_scale(
            cue_a=cue_a,
            cue_b=cue_b,
            cue_length_cm=cue_length_cm,
            typical_hold_width_px=width_px,
        )
    except ValueError as exc:
        raise PlanError(
            "Tap two points on a known length, or confirm holds so scale can use a 12 cm hold width."
        ) from exc

    envelope = reach_envelope(climber)
    try:
        sequence = plan_sequence(in_play, scale, envelope)
    except SearchBudgetExceeded as exc:
        raise PlanError(
            "Could not finish a beta in time. Try fewer holds, or mark unused holds off."
        ) from exc
    moves = describe_sequence(sequence, envelope)
    return PlanResult(
        sequence=sequence,
        moves=moves,
        scale=scale,
        envelope=envelope,
        used_hold_ids=tuple(item.hold.id for item in in_play),
    )
