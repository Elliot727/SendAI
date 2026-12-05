"""Graph search for a body-aware sequence on confirmed holds.

A* with centimetre edge weights, limited by the climber's wingspan envelope.
Off holds are ignored. Confirmed used holds must be visited. A hand finishes.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from heapq import heappop, heappush

from sendai.geometry import distance_cm
from sendai.types import (
    ConfirmedHold,
    Grip,
    Hold,
    Limb,
    Move,
    ReachEnvelope,
    Scale,
    SequenceResult,
    Style,
)

_HANDS: tuple[Limb, Limb] = ("left_hand", "right_hand")
_FEET: tuple[Limb, Limb] = ("left_foot", "right_foot")
_STATE_BUDGET = 25_000
_FOOT_FROM_HIP = 0.65
_FOOT_SPAN_RATIO = 0.48
_HEEL_BEHIND_RATIO = 0.08
_DROP_KNEE_RATIO = 0.32
_DYNO_SPAN_RATIO = 0.70


class SearchBudgetExceeded(RuntimeError):
    """A* expanded `state_budget` states without reaching a goal."""


@dataclass(frozen=True, slots=True)
class _Body:
    left_hand: str
    right_hand: str
    left_foot: str | None
    right_foot: str | None
    visited: frozenset[str]


def plan_sequence(
    holds: Sequence[ConfirmedHold],
    scale: Scale,
    envelope: ReachEnvelope,
    *,
    state_budget: int = _STATE_BUDGET,
) -> SequenceResult:
    """Plan a numbered beta from confirmed holds.

    One start hold opens both hands as a match. Two distinct starts put
    left and right on the lowest pair.
    """
    if scale.cm_per_px <= 0:
        raise ValueError("cm_per_px must be positive")
    if envelope.max_reach_cm <= 0:
        raise ValueError("reach envelope is empty")
    if state_budget <= 0:
        raise ValueError("state_budget must be positive")

    in_play = tuple(item for item in holds if item.role != "off")
    starts = tuple(item for item in in_play if item.role == "start")
    finishes = tuple(item for item in in_play if item.role == "finish")
    used = tuple(item for item in in_play if item.role == "used")
    start_ids = tuple(item.hold.id for item in starts)
    finish_id = finishes[0].hold.id if finishes else None

    if not starts:
        raise ValueError("at least one start hold is required")
    if finish_id is None:
        raise ValueError("at least one finish hold is required")

    by_id = {item.hold.id: item.hold for item in in_play}
    left_id, right_id, extra_starts = _establish_starts(starts)
    required = frozenset(item.hold.id for item in used) | frozenset(extra_starts)
    start_body = _Body(
        left_hand=left_id,
        right_hand=right_id,
        left_foot=None,
        right_foot=None,
        visited=frozenset({left_id, right_id}),
    )
    found = _search(
        start_body,
        by_id,
        required,
        finish_id,
        scale,
        envelope,
        state_budget,
    )
    return SequenceResult(
        moves=found if found is not None else (),
        start_hold_ids=start_ids,
        finish_hold_id=finish_id,
    )


def _establish_starts(starts: tuple[ConfirmedHold, ...]) -> tuple[str, str, tuple[str, ...]]:
    """Open both hands on one matched start, or left/right on the lowest pair."""
    if len(starts) == 1:
        hid = starts[0].hold.id
        return hid, hid, ()
    lowest = sorted(starts, key=lambda item: (-item.hold.cy, item.hold.id))
    left, right = sorted(lowest[:2], key=lambda item: (item.hold.cx, item.hold.id))
    extra = tuple(item.hold.id for item in lowest[2:])
    return left.hold.id, right.hold.id, extra


def _limb_hold(body: _Body, limb: Limb) -> str | None:
    if limb == "left_hand":
        return body.left_hand
    if limb == "right_hand":
        return body.right_hand
    if limb == "left_foot":
        return body.left_foot
    return body.right_foot


def _place(body: _Body, limb: Limb, hold_id: str) -> _Body:
    visited = body.visited | {hold_id}
    if limb == "left_hand":
        return _Body(hold_id, body.right_hand, body.left_foot, body.right_foot, visited)
    if limb == "right_hand":
        return _Body(body.left_hand, hold_id, body.left_foot, body.right_foot, visited)
    if limb == "left_foot":
        return _Body(body.left_hand, body.right_hand, hold_id, body.right_foot, visited)
    return _Body(body.left_hand, body.right_hand, body.left_foot, hold_id, visited)


def _is_goal(body: _Body, required: frozenset[str], finish_id: str) -> bool:
    if not required <= body.visited:
        return False
    return body.left_hand == finish_id or body.right_hand == finish_id


def _heuristic(
    body: _Body,
    by_id: dict[str, Hold],
    required: frozenset[str],
    finish_id: str,
    scale: Scale,
) -> float:
    missing = set(required - body.visited)
    if body.left_hand != finish_id and body.right_hand != finish_id:
        missing.add(finish_id)
    if not missing:
        return 0.0
    hands = (by_id[body.left_hand], by_id[body.right_hand])
    return min(
        distance_cm((hand.cx, hand.cy), (by_id[hid].cx, by_id[hid].cy), scale)
        for hand in hands
        for hid in missing
    )


def _search(
    start: _Body,
    by_id: dict[str, Hold],
    required: frozenset[str],
    finish_id: str,
    scale: Scale,
    envelope: ReachEnvelope,
    state_budget: int,
) -> tuple[Move, ...] | None:
    if _is_goal(start, required, finish_id):
        return ()
    heap: list[tuple[float, float, int, _Body]] = []
    counter = 0
    heappush(heap, (_heuristic(start, by_id, required, finish_id, scale), 0.0, counter, start))
    best_g = {start: 0.0}
    came_from: dict[_Body, tuple[_Body, Move]] = {}
    closed: set[_Body] = set()
    hold_ids = tuple(sorted(by_id))

    while heap:
        if len(closed) >= state_budget:
            raise SearchBudgetExceeded(
                f"expanded {state_budget} states without a sequence"
            )
        _, g, _, body = heappop(heap)
        if body in closed:
            continue
        closed.add(body)
        if _is_goal(body, required, finish_id):
            return _unwind(came_from, body)
        for nxt, move, cost in _successors(body, by_id, hold_ids, scale, envelope):
            ng = g + cost
            if ng >= best_g.get(nxt, float("inf")):
                continue
            best_g[nxt] = ng
            came_from[nxt] = (body, move)
            counter += 1
            f = ng + _heuristic(nxt, by_id, required, finish_id, scale)
            heappush(heap, (f, ng, counter, nxt))
    return None


def _unwind(came_from: dict[_Body, tuple[_Body, Move]], goal: _Body) -> tuple[Move, ...]:
    steps: list[Move] = []
    body = goal
    while body in came_from:
        prev, move = came_from[body]
        steps.append(move)
        body = prev
    steps.reverse()
    return tuple(
        Move(
            index=i,
            hold_id=m.hold_id,
            limb=m.limb,
            style=m.style,
            grip=m.grip,
            from_hold_id=m.from_hold_id,
            distance_cm=m.distance_cm,
        )
        for i, m in enumerate(steps, start=1)
    )


def _successors(
    body: _Body,
    by_id: dict[str, Hold],
    hold_ids: tuple[str, ...],
    scale: Scale,
    envelope: ReachEnvelope,
) -> Iterator[tuple[_Body, Move, float]]:
    for limb in (*_HANDS, *_FEET):
        src_id = _limb_hold(body, limb)
        for dst_id in hold_ids:
            if dst_id == src_id:
                continue
            if limb in _HANDS:
                ok, dist = _hand_ok(body, limb, dst_id, by_id, scale, envelope)
            else:
                ok, dist = _foot_ok(body, limb, dst_id, by_id, scale, envelope)
            if not ok:
                continue
            nxt = _place(body, limb, dst_id)
            src_hold = by_id[src_id] if src_id is not None else None
            dst_hold = by_id[dst_id]
            travel = (
                0.0
                if src_hold is None
                else distance_cm((src_hold.cx, src_hold.cy), (dst_hold.cx, dst_hold.cy), scale)
            )
            recorded_limb: Limb = limb
            if limb in _HANDS:
                other = body.right_hand if limb == "left_hand" else body.left_hand
                if other == dst_id:
                    recorded_limb = "match"
            style = _style(recorded_limb, body, dst_hold, by_id, scale, envelope, travel)
            move = Move(
                index=0,
                hold_id=dst_id,
                limb=recorded_limb,
                style=style,
                grip=_grip(dst_hold),
                from_hold_id=src_id,
                distance_cm=travel,
            )
            cost = travel if travel > 0 else dist
            yield nxt, move, cost if cost > 0 else envelope.height_cm * 0.01


def _hand_ok(
    body: _Body,
    limb: Limb,
    dst_id: str,
    by_id: dict[str, Hold],
    scale: Scale,
    envelope: ReachEnvelope,
) -> tuple[bool, float]:
    other_id = body.right_hand if limb == "left_hand" else body.left_hand
    dst = by_id[dst_id]
    other = by_id[other_id]
    span = distance_cm((other.cx, other.cy), (dst.cx, dst.cy), scale)
    if span > envelope.max_reach_cm:
        return False, span
    return True, span


def _foot_ok(
    body: _Body,
    limb: Limb,
    dst_id: str,
    by_id: dict[str, Hold],
    scale: Scale,
    envelope: ReachEnvelope,
) -> tuple[bool, float]:
    dst = by_id[dst_id]
    lh, rh = by_id[body.left_hand], by_id[body.right_hand]
    hip_x = (lh.cx + rh.cx) / 2.0
    hip_y = (lh.cy + rh.cy) / 2.0
    hip_dist = distance_cm((hip_x, hip_y), (dst.cx, dst.cy), scale)
    if hip_dist > _FOOT_FROM_HIP * envelope.height_cm:
        return False, hip_dist
    other_id = body.right_foot if limb == "left_foot" else body.left_foot
    if other_id is not None:
        span = distance_cm(
            (by_id[other_id].cx, by_id[other_id].cy), (dst.cx, dst.cy), scale
        )
        if span > _FOOT_SPAN_RATIO * envelope.height_cm:
            return False, hip_dist
    return True, hip_dist


def _style(
    limb: Limb,
    body: _Body,
    dst: Hold,
    by_id: dict[str, Hold],
    scale: Scale,
    envelope: ReachEnvelope,
    travel: float,
) -> Style:
    if limb == "match":
        return "static"
    if limb in _HANDS:
        if travel > _DYNO_SPAN_RATIO * envelope.wingspan_cm:
            return "dyno"
        if travel > envelope.comfortable_reach_cm:
            return "lock_off"
        return "static"
    lh, rh = by_id[body.left_hand], by_id[body.right_hand]
    hip_x = (lh.cx + rh.cx) / 2.0
    hip_y = (lh.cy + rh.cy) / 2.0
    behind = _heel_behind(limb, dst, hip_x, envelope.height_cm, scale)
    above = dst.cy < hip_y
    if behind and above:
        return "heel_hook"
    other_id = body.right_foot if limb == "left_foot" else body.left_foot
    if other_id is None:
        return "flag"
    other = by_id[other_id]
    span = abs(dst.cx - other.cx) * scale.cm_per_px
    if span > _DROP_KNEE_RATIO * envelope.height_cm:
        return "drop_knee"
    return "static"


def _heel_behind(
    limb: Limb, dst: Hold, hip_x: float, height_cm: float, scale: Scale
) -> bool:
    margin_px = (_HEEL_BEHIND_RATIO * height_cm) / scale.cm_per_px
    if limb == "left_foot":
        return dst.cx < hip_x - margin_px
    return dst.cx > hip_x + margin_px


def _grip(hold: Hold) -> Grip:
    width = hold.radius * 2.0
    if width >= 32:
        return "jug"
    if width >= 20:
        return "edge"
    if width >= 12:
        return "crimp"
    return "pinch"
