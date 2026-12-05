"""Hold detection on a gym wall photo.

The public surface is `decode_image` and `detect_holds`. Detection itself is
classical OpenCV (LAB chroma, HSV gates, morphology, contours, circular hue
clustering in OpenCV HSV 0–179) and is filled in a follow-up change. No
`cv2.dnn`, ONNX, or model APIs.

Photo space is the EXIF-oriented, long-edge-capped BGR uint8 array so overlay
coordinates match what the climber sees.
"""

from __future__ import annotations

from io import BytesIO

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from sendai.types import DetectionResult, LONG_EDGE_PX

MAX_DECODE_BYTES = 16 * 1024 * 1024
MIN_SIDE_PX = 8

_HEIC_BRANDS = frozenset({b"heic", b"heif", b"heix", b"hevc", b"mif1", b"msf1", b"heis"})

MSG_EMPTY = "Upload a wall photo."
MSG_TOO_LARGE = "Photo exceeds 16 MB."
MSG_HEIC = "Use a JPEG or PNG. iPhone HEIC photos will not read."
MSG_UNREADABLE = "That photo could not be read. Use a JPEG or PNG."
MSG_TOO_SMALL = "That photo is too small to read a wall."
MSG_NOT_BGR = "expected uint8 BGR image with shape (H, W, 3)"


class ImageError(ValueError):
    """Climber-facing image failure."""


class ImageTooLargeError(ImageError):
    pass


class UnsupportedImageError(ImageError):
    pass


def is_heic(data: bytes) -> bool:
    if len(data) < 12:
        return False
    if data[4:8] != b"ftyp":
        return False
    header = data[8:24].lower()
    if data[8:12].lower() in _HEIC_BRANDS:
        return True
    return any(brand in header for brand in _HEIC_BRANDS)


def cap_long_edge(image: np.ndarray, long_edge: int = LONG_EDGE_PX) -> np.ndarray:
    """Scale so max(H, W) is at most `long_edge`. Blob thresholds stay stable."""
    height, width = image.shape[:2]
    longest = max(height, width)
    if longest <= long_edge:
        return image
    scale = long_edge / longest
    new_w = max(1, int(round(width * scale)))
    new_h = max(1, int(round(height * scale)))
    return cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)


def _as_bgr_uint8(image: np.ndarray) -> np.ndarray:
    if image.ndim != 3 or image.shape[2] != 3:
        raise ImageError(MSG_NOT_BGR)
    if image.dtype != np.uint8:
        raise ImageError(MSG_NOT_BGR)
    return np.ascontiguousarray(image)


def decode_image(data: bytes) -> np.ndarray:
    """Decode JPEG/PNG/WebP to EXIF-oriented BGR uint8, capped on the long edge."""
    if not data:
        raise ImageError(MSG_EMPTY)
    if len(data) > MAX_DECODE_BYTES:
        raise ImageTooLargeError(MSG_TOO_LARGE)
    if is_heic(data):
        raise UnsupportedImageError(MSG_HEIC)
    try:
        with Image.open(BytesIO(data)) as pil:
            pil = ImageOps.exif_transpose(pil)
            rgb = pil.convert("RGB")
            array = np.asarray(rgb)
    except UnidentifiedImageError as exc:
        raise ImageError(MSG_UNREADABLE) from exc
    except OSError as exc:
        raise ImageError(MSG_UNREADABLE) from exc
    bgr = cv2.cvtColor(array, cv2.COLOR_RGB2BGR)
    bgr = _as_bgr_uint8(bgr)
    bgr = cap_long_edge(bgr)
    height, width = bgr.shape[:2]
    if height < MIN_SIDE_PX or width < MIN_SIDE_PX:
        raise ImageError(MSG_TOO_SMALL)
    return bgr


def detect_holds(image: np.ndarray) -> DetectionResult:
    """Propose holds and colour clusters.

    Returns an empty hold list until classical detection lands. Image size is
    always the working (EXIF-oriented, long-edge-capped) photo space.
    """
    if not isinstance(image, np.ndarray):
        raise TypeError("image must be a numpy array")
    prepared = cap_long_edge(_as_bgr_uint8(image))
    height, width = prepared.shape[:2]
    if height < MIN_SIDE_PX or width < MIN_SIDE_PX:
        raise ImageError(MSG_TOO_SMALL)
    return DetectionResult(
        holds=(),
        clusters=(),
        image_width=int(width),
        image_height=int(height),
    )
