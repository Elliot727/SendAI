"""Reach envelopes, scale cues, and pixel-to-centimetre conversion.

Distances come from the climber's body plus a scale cue on the photo.
No model infers centimetres. If the climber does not tap a known length,
centimetres use a 12 cm typical hold-width assumption.
"""

from __future__ import annotations

import math
from typing import Sequence

from sendai.types import Climber, Point, ReachEnvelope, Scale

DEFAULT_HOLD_WIDTH_CM = 12.0

# Font grades used by the gym UI. Index 0 is easiest.
FONT_GRADES: tuple[str, ...] = (
    "4",
    "4+",
    "5",
    "5+",
    "6A",
    "6A+",
    "6B",
    "6B+",
    "6C",
    "6C+",
    "7A",
    "7A+",
    "7B",
    "7B+",
    "7C",
    "7C+",
    "8A",
    "8A+",
    "8B",
    "8B+",
)

# Comfortable reach shrinks as grade rises (smaller holds, more extension).
_GRADE_FACTOR_AT_6A = 1.0
_GRADE_FACTOR_PER_STEP = 0.018
_MIN_GRADE_FACTOR = 0.78


def pixel_distance(a: Point, b: Point) -> float:
    return math.hypot(b[0] - a[0], b[1] - a[1])


def distance_cm(a: Point, b: Point, scale: Scale) -> float:
    if scale.cm_per_px <= 0:
        raise ValueError("cm_per_px must be positive")
    return pixel_distance(a, b) * scale.cm_per_px


def wingspan_cm(climber: Climber) -> float:
    if climber.height_cm <= 0:
        raise ValueError("height_cm must be positive")
    if climber.reach_as == "wingspan":
        if climber.wingspan_cm is None or climber.wingspan_cm <= 0:
            raise ValueError("wingspan_cm is required when reach is wingspan")
        return float(climber.wingspan_cm)
    ape = 0.0 if climber.ape_index_cm is None else float(climber.ape_index_cm)
    return float(climber.height_cm) + ape


def grade_factor(grade: str) -> float:
    key = grade.strip().upper().replace("FONT", "").strip()
    try:
        index = FONT_GRADES.index(key)
    except ValueError as exc:
        raise ValueError(f"unsupported Font grade: {grade}") from exc
    six_a = FONT_GRADES.index("6A")
    factor = _GRADE_FACTOR_AT_6A - (index - six_a) * _GRADE_FACTOR_PER_STEP
    return max(_MIN_GRADE_FACTOR, min(1.12, factor))


def reach_envelope(climber: Climber) -> ReachEnvelope:
    span = wingspan_cm(climber)
    factor = grade_factor(climber.grade)
    max_reach = span / 2.0
    comfortable = max_reach * 0.88 * factor
    return ReachEnvelope(
        height_cm=float(climber.height_cm),
        wingspan_cm=span,
        max_reach_cm=max_reach,
        comfortable_reach_cm=comfortable,
        grade=climber.grade.strip().upper().replace("FONT", "").strip(),
        grade_factor=factor,
    )


def resolve_scale(
    *,
    cue_a: Point | None = None,
    cue_b: Point | None = None,
    cue_length_cm: float | None = None,
    typical_hold_width_px: float | None = None,
    default_hold_width_cm: float = DEFAULT_HOLD_WIDTH_CM,
) -> Scale:
    """Convert pixels to centimetres.

    Prefer a two-point cue on a known length. Otherwise assume a typical
    commercial hold is `default_hold_width_cm` across.
    """
    if (
        cue_a is not None
        and cue_b is not None
        and cue_length_cm is not None
        and cue_length_cm > 0
    ):
        span_px = pixel_distance(cue_a, cue_b)
        if span_px < 1.0:
            raise ValueError("scale cue points are too close")
        return Scale(
            cm_per_px=cue_length_cm / span_px,
            source="cue",
            cue_a=cue_a,
            cue_b=cue_b,
            cue_length_cm=float(cue_length_cm),
        )

    width_px = typical_hold_width_px if typical_hold_width_px and typical_hold_width_px > 0 else None
    if width_px is None:
        raise ValueError("need a scale cue or a typical hold width in pixels")
    return Scale(
        cm_per_px=default_hold_width_cm / width_px,
        source="hold_width",
        cue_length_cm=default_hold_width_cm,
    )


def typical_hold_width_px(radii: Sequence[float]) -> float | None:
    positive = [float(r) * 2.0 for r in radii if r > 0]
    if not positive:
        return None
    ordered = sorted(positive)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2.0
