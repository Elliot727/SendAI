from __future__ import annotations

from sendai.types import Limb, Move, ReachEnvelope, SequenceResult

_LIMB: dict[Limb, str] = {
    "left_hand": "Left hand",
    "right_hand": "Right hand",
    "left_foot": "Left foot",
    "right_foot": "Right foot",
    "match": "Match",
}

_REACH_LIMBS = frozenset({"left_hand", "right_hand", "match"})


def describe_move(move: Move, envelope: ReachEnvelope) -> str:
    """Spotting copy for one move.

    ``move.distance_cm`` is centimetres up the wall. Image ``Hold.cy``
    increases downward. Sequence flips before this function runs.
    """
    if envelope.max_reach_cm <= 0:
        raise ValueError("reach envelope is empty")
    if move.index < 1:
        raise ValueError("index must be >= 1")

    full = (
        move.limb in _REACH_LIMBS
        and move.distance_cm > envelope.comfortable_reach_cm
    )
    return _spot(move, _head(move, full))


def describe_sequence(
    sequence: SequenceResult, envelope: ReachEnvelope
) -> tuple[Move, ...]:
    return tuple(
        Move(
            index=move.index,
            hold_id=move.hold_id,
            limb=move.limb,
            style=move.style,
            grip=move.grip,
            from_hold_id=move.from_hold_id,
            distance_cm=move.distance_cm,
            copy=describe_move(move, envelope),
        )
        for move in sequence.moves
    )


def _head(move: Move, full: bool) -> str:
    grip = move.grip
    if move.limb == "match":
        head = f"Match the {grip}"
    elif move.index == 1:
        head = f"{_LIMB[move.limb]} on the {grip}"
    else:
        head = f"{_LIMB[move.limb]} to the {grip}"
    if full:
        head += " at full reach"
    if move.index == 1:
        head += " to start"
    return head


def _opposite_side(limb: Limb) -> str:
    if limb.startswith("left"):
        return "right"
    if limb.startswith("right"):
        return "left"
    return "right"


def _spot(move: Move, head: str) -> str:
    style = move.style
    if style == "static":
        return f"{head}. Smear and stay tight."
    if style == "dyno":
        return f"Dyno {_lower_first(head)}. Commit."
    if style == "drop_knee":
        return f"Drop the {_opposite_side(move.limb)} knee. {head}."
    if style == "heel_hook":
        if move.limb in {"left_foot", "right_foot"}:
            return f"Heel-hook the {move.grip}. {_LIMB[move.limb]}."
        return f"Heel-hook. {head}."
    if style == "toe_hook":
        return f"Toe-hook the {move.grip}. {_LIMB[move.limb]}."
    if style == "lock_off":
        return f"{head}. Lock off."
    if style == "flag":
        return f"{head}. Flag the free leg."
    if style == "mantle":
        return f"Mantle the {move.grip}. {_LIMB[move.limb]}."
    raise ValueError(f"unknown style {style!r}")


def _lower_first(text: str) -> str:
    if not text:
        return text
    return text[0].lower() + text[1:]
