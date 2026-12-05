"""Shared pipeline types.

These shapes are the contract between detect, geometry, sequence, coach,
the FastAPI layer, and the gym UI. Later PRs fill algorithm bodies; they
should not rename these fields without a matching UI and API change.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

Point = tuple[float, float]
BBox = tuple[float, float, float, float]  # x, y, width, height

# OpenCV HSV hue is 0–179 inclusive. Colour clustering is circular in that space
# (hue 0 and 179 are neighbours). Not 0–360, not OpenCV hue*2.
OPENCV_HUE_MIN = 0.0
OPENCV_HUE_MAX = 179.0

# Working resolution for detect: long edge in pixels after EXIF orientation.
LONG_EDGE_PX = 1600
HoldRole = Literal["start", "used", "finish", "off"]
Limb = Literal["left_hand", "right_hand", "left_foot", "right_foot", "match"]
Style = Literal[
    "static",
    "dyno",
    "drop_knee",
    "heel_hook",
    "toe_hook",
    "lock_off",
    "flag",
    "mantle",
]
Grip = Literal["jug", "crimp", "pinch", "sloper", "pocket", "edge", "volume"]
ScaleSource = Literal["cue", "hold_width"]
ReachAs = Literal["ape_index", "wingspan"]


@dataclass(frozen=True, slots=True)
class Hold:
    id: str
    cx: float
    cy: float
    radius: float
    # OpenCV HSV hue in [OPENCV_HUE_MIN, OPENCV_HUE_MAX]; cluster circularly.
    hue: float
    cluster_id: str
    bbox: BBox = (0.0, 0.0, 0.0, 0.0)
    contour: tuple[Point, ...] = ()


@dataclass(frozen=True, slots=True)
class ColourCluster:
    id: str
    # OpenCV HSV hue in [OPENCV_HUE_MIN, OPENCV_HUE_MAX]; cluster circularly.
    hue: float
    rgb: tuple[int, int, int]
    hold_ids: tuple[str, ...]
    hold_count: int


@dataclass(frozen=True, slots=True)
class ConfirmedHold:
    hold: Hold
    role: HoldRole


@dataclass(frozen=True, slots=True)
class Climber:
    height_cm: float
    grade: str
    ape_index_cm: float | None = None
    wingspan_cm: float | None = None
    reach_as: ReachAs = "ape_index"


@dataclass(frozen=True, slots=True)
class Scale:
    cm_per_px: float
    source: ScaleSource
    cue_a: Point | None = None
    cue_b: Point | None = None
    cue_length_cm: float | None = None


@dataclass(frozen=True, slots=True)
class ReachEnvelope:
    height_cm: float
    wingspan_cm: float
    max_reach_cm: float
    comfortable_reach_cm: float
    grade: str
    grade_factor: float


@dataclass(frozen=True, slots=True)
class Move:
    index: int
    hold_id: str
    limb: Limb
    style: Style
    grip: Grip
    from_hold_id: str | None
    distance_cm: float
    copy: str = ""


@dataclass(frozen=True, slots=True)
class DetectionResult:
    holds: tuple[Hold, ...]
    clusters: tuple[ColourCluster, ...]
    image_width: int
    image_height: int


@dataclass(frozen=True, slots=True)
class SequenceResult:
    moves: tuple[Move, ...]
    start_hold_ids: tuple[str, ...]
    finish_hold_id: str | None


@dataclass(frozen=True, slots=True)
class PlanResult:
    sequence: SequenceResult
    moves: tuple[Move, ...]
    scale: Scale
    envelope: ReachEnvelope
    used_hold_ids: tuple[str, ...] = field(default_factory=tuple)
