"""Templated climber-language copy from geometry.

Copy is assembled from limb, grip, style, and reach — never from a language
model. Style lines are clauses so they can follow a reach cue; match does not
take “on the”; full-reach applies to hands only.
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

# Clauses, not title-cased sentences — they follow an em dash on full reach.
_STYLE: dict[Style, str] = {
    "static": "stay compact and move static",
    "dyno": "commit; this is a dyno",
    "drop_knee": "drop the knee and rotate through the hip",
    "heel_hook": "hook the heel and pull the hip in",
    "toe_hook": "toe-hook and keep tension through the core",
    "lock_off": "lock off and take the next hold on a quiet flag",
    "flag": "flag the free leg to keep the swing out",
    "mantle": "mantle and press the hip to the wall",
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

_HAND_LIMBS: frozenset[Limb] = frozenset({"left_hand", "right_hand", "match"})


def _hold_phrase(limb: Limb, grip: str) -> str:
    if limb == "match":
        return f"Match the {grip}"
    return f"{_LIMB[limb]} on the {grip}"


def _sentence(clause: str) -> str:
    return clause[:1].upper() + clause[1:] + "."


def describe_move(move: Move, envelope: ReachEnvelope) -> str:
    """One or two sentences of spotting copy for a single move."""
    if envelope.max_reach_cm <= 0:
        raise ValueError("reach envelope is empty")
    grip = _GRIP[move.grip]
    phrase = _hold_phrase(move.limb, grip)
    style = _STYLE[move.style]
    hand = move.limb in _HAND_LIMBS
    stretched = hand and move.distance_cm > envelope.comfortable_reach_cm

    if move.index == 1:
        head = f"{phrase} to start."
        if hand:
            return f"{head} Set the shoulders before you leave the ground, and {style}."
        return f"{head} {_sentence(style)}"
    if stretched:
        return f"{phrase}. It is at full reach — {style}."
    return f"{phrase}. {_sentence(style)}"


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
