"""Hold detection on a gym wall photo.

The public surface is `decode_image` and `detect_holds`. Detection itself is
classical OpenCV (LAB chroma, HSV gates, morphology, contours, hue clustering)
and is filled in a follow-up change. This module still depends on OpenCV so the
server can decode phone photos today.
"""

from __future__ import annotations

import cv2
import numpy as np

from sendai.types import DetectionResult

MAX_DECODE_BYTES = 16 * 1024 * 1024


def decode_image(data: bytes) -> np.ndarray:
    """Decode JPEG/PNG/WebP bytes to a BGR uint8 image (H, W, 3)."""
    if not data:
        raise ValueError("empty image")
    if len(data) > MAX_DECODE_BYTES:
        raise ValueError("image exceeds 16 MB")
    buffer = np.frombuffer(data, dtype=np.uint8)
    image = cv2.imdecode(buffer, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("unreadable image")
    if image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("expected a colour image")
    return image


def detect_holds(image: np.ndarray) -> DetectionResult:
    """Propose holds and colour clusters.

    Returns an empty hold list until classical detection lands. Image size is
    always populated so the overlay can map later detections into photo space.
    """
    if not isinstance(image, np.ndarray):
        raise TypeError("image must be a numpy array")
    if image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("expected BGR image with shape (H, W, 3)")
    height, width = image.shape[:2]
    if height < 8 or width < 8:
        raise ValueError("image is too small to read a wall")
    return DetectionResult(
        holds=(),
        clusters=(),
        image_width=int(width),
        image_height=int(height),
    )
