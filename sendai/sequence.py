"""Graph search for a body-aware sequence on confirmed holds.

Reach-limited search from height, ape index / wingspan, and grade is filled
in a follow-up change. Today this returns start and finish ids with no moves
so the rest of the stack can import and call the same function.
"""

from __future__ import annotations

from collections.abc import Sequence

from sendai.types import ConfirmedHold, ReachEnvelope, Scale, SequenceResult


def plan_sequence(
    holds: Sequence[ConfirmedHold],
    scale: Scale,
    envelope: ReachEnvelope,
) -> SequenceResult:
    """Plan a numbered beta from confirmed holds.

    Returns no moves until the search engine lands. Start and finish ids are
    still extracted so the API contract is stable.
    """
    if scale.cm_per_px <= 0:
        raise ValueError("cm_per_px must be positive")
    if envelope.max_reach_cm <= 0:
        raise ValueError("reach envelope is empty")

    starts = tuple(item.hold.id for item in holds if item.role == "start")
    finishes = [item.hold.id for item in holds if item.role == "finish"]
    return SequenceResult(
        moves=(),
        start_hold_ids=starts,
        finish_hold_id=finishes[0] if finishes else None,
    )
