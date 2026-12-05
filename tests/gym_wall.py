from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

COLOURS = {
    "red": (36, 32, 210),
    "yellow": (28, 210, 230),
    "blue": (190, 72, 28),
    "green": (48, 175, 42),
    "orange": (24, 105, 235),
    "purple": (165, 42, 145),
}


@dataclass(frozen=True, slots=True)
class PlantedHold:
    colour: str
    cx: int
    cy: int
    rx: int
    ry: int
    angle: float
    bgr: tuple[int, int, int]


def plywood(width: int, height: int, seed: int = 1) -> np.ndarray:
    rng = np.random.default_rng(seed)
    base = np.array([78.0, 126.0, 168.0], dtype=np.float32)
    image = np.full((height, width, 3), base, dtype=np.float32)
    image += rng.normal(0.0, 5.5, image.shape).astype(np.float32)
    ys = np.arange(height, dtype=np.float32)[:, None]
    xs = np.arange(width, dtype=np.float32)[None, :]
    grain = 7.0 * np.sin(ys / 11.0) + 4.0 * np.sin(xs / 37.0)
    image[:, :, 0] += grain * 0.25
    image[:, :, 1] += grain * 0.45
    image[:, :, 2] += grain * 0.7
    return np.clip(image, 0, 255).astype(np.uint8)


def paint_hold(image: np.ndarray, planted: PlantedHold) -> None:
    center = (int(planted.cx), int(planted.cy))
    edge = tuple(max(0, channel - 45) for channel in planted.bgr)
    cv2.ellipse(image, center, (planted.rx, planted.ry), planted.angle, 0, 360, edge, -1, cv2.LINE_AA)
    inner = (max(3, planted.rx - 3), max(3, planted.ry - 3))
    cv2.ellipse(image, center, inner, planted.angle, 0, 360, planted.bgr, -1, cv2.LINE_AA)


def _hold(colour: str, cx: int, cy: int, rx: int, ry: int, angle: float = 0.0) -> PlantedHold:
    return PlantedHold(colour, cx, cy, rx, ry, angle, COLOURS[colour])


def two_colour_wall(width: int = 720, height: int = 1080, seed: int = 7) -> tuple[np.ndarray, tuple[PlantedHold, ...]]:
    image = plywood(width, height, seed=seed)
    planted = (
        _hold("red", 210, 980, 34, 26, -12),
        _hold("red", 430, 990, 32, 28, 8),
        _hold("red", 250, 820, 30, 24, 18),
        _hold("red", 470, 760, 36, 27, -6),
        _hold("red", 300, 600, 28, 30, 22),
        _hold("red", 520, 470, 33, 25, 4),
        _hold("red", 340, 300, 31, 29, -16),
        _hold("red", 390, 120, 38, 28, 10),
        _hold("yellow", 120, 540, 29, 24, 14),
        _hold("yellow", 90, 320, 27, 25, -8),
        _hold("yellow", 150, 160, 26, 22, 20),
        _hold("blue", 620, 880, 32, 24, 6),
        _hold("blue", 640, 640, 28, 26, -18),
        _hold("blue", 600, 240, 30, 23, 12),
    )
    for hold in planted:
        paint_hold(image, hold)
    return image, planted
