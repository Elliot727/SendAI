"""SendAI — classical vision and geometry for indoor gym boulders."""

from sendai.coach import describe_move, describe_sequence
from sendai.detect import decode_image, detect_holds
from sendai.geometry import reach_envelope, resolve_scale, wingspan_cm
from sendai.pipeline import plan
from sendai.sequence import plan_sequence
from sendai.types import (
    LONG_EDGE_PX,
    OPENCV_HUE_MAX,
    OPENCV_HUE_MIN,
    Climber,
    ColourCluster,
    ConfirmedHold,
    DetectionResult,
    Hold,
    Move,
    PlanResult,
    ReachEnvelope,
    Scale,
    SequenceResult,
)

__all__ = [
    "Climber",
    "ColourCluster",
    "ConfirmedHold",
    "DetectionResult",
    "Hold",
    "LONG_EDGE_PX",
    "Move",
    "OPENCV_HUE_MAX",
    "OPENCV_HUE_MIN",
    "PlanResult",
    "ReachEnvelope",
    "Scale",
    "SequenceResult",
    "decode_image",
    "describe_move",
    "describe_sequence",
    "detect_holds",
    "plan",
    "plan_sequence",
    "reach_envelope",
    "resolve_scale",
    "wingspan_cm",
]
