"""Templated climber-language copy from geometry.

Copy is assembled from limb, grip, style, and reach — never from a language
model. A follow-up PR expands these templates; the functions exist so sequence
results can be annotated today.
"""

from __future__ import annotations

from sendai.types import Grip, Limb, Move, ReachEnvelope, SequenceResult, Style

_LIMB: dict[Limb, str] = {
    "left_hand": "Left hand",
    "right_hand": "Right hand",
    "left_foot": "Left foot",
    "right_foot": "Right foot",
    "match": "Match",
}

_STYLE: dict[Style, str] = {
    "static": "Stay compact and move static.",
    "dyno": "Commit — this is a dyno.",
    "drop_knee": "Drop the knee and rotate through the hip.",
    "heel_hook": "Hook the heel and pull the hip in.",
    "toe_hook": "Toe-hook and keep tension through the core.",
    "lock_off": "Lock off and take the next hold on a quiet flag.",
    "flag": "Flag the free leg to keep the swing out.",
    "mantle": "Mantle and press the hip to the wall.",
}

_GRIP: dict[Grip, str] = {
    "jug": "jug",
    "crimp": "crimp",
    "pinch": "pinch",
    "sloper": "sloper",
    "pocket": "pocket",
    "edge": "edge",
    "volume": "volume",
}


def describe_move(move: Move, envelope: ReachEnvelope) -> str:
    """One sentence of spotting copy for a single move."""
    if envelope.max_reach_cm <= 0:
        raise ValueError("reach envelope is empty")
    limb = _LIMB[move.limb]
    grip = _GRIP[move.grip]
    style = _STYLE[move.style]
    if move.index == 1:
        return f"{limb} on the {grip} to start. Set the shoulders before you leave the ground."
    if move.distance_cm > envelope.comfortable_reach_cm:
        return f"{limb} on the {grip}. It is at full reach — {style}"
    return f"{limb} on the {grip}. {style}"


def describe_sequence(
    sequence: SequenceResult, envelope: ReachEnvelope
) -> tuple[Move, ...]:
    """Return the sequence moves with `copy` filled from geometry."""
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
