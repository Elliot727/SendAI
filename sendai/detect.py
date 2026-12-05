"""Hold detection on a gym wall photo.

The public surface is `decode_image` and `detect_holds`. Detection is
classical OpenCV (LAB chroma, HSV gates, morphology, contours, circular hue
clustering in OpenCV HSV 0–179). No `cv2.dnn`, ONNX, or model APIs.

Photo space is the EXIF-oriented, long-edge-capped BGR uint8 array so overlay
coordinates match what the climber sees. Holds have no role.
"""

from __future__ import annotations

from io import BytesIO
from typing import TypedDict

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from sendai.types import (
    LONG_EDGE_PX,
    OPENCV_HUE_MAX,
    OPENCV_HUE_MIN,
    ColourCluster,
    DetectionResult,
    Hold,
)

MAX_DECODE_BYTES = 16 * 1024 * 1024
MIN_SIDE_PX = 8
_HUE_PERIOD = 180.0
_HUE_MERGE = 14.0
_MIN_AREA_FRAC = 0.00022
_MAX_AREA_FRAC = 0.07
_MIN_AREA_PX = 28
_MAX_ASPECT = 4.8
_MIN_CIRCULARITY = 0.10
_CHROMA_FLOOR = 16.0
_RESIDUAL_FLOOR = 7.0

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


class _Blob(TypedDict):
    x: float
    y: float
    area: float
    contour: tuple[tuple[int, int], ...]
    bbox: tuple[int, int, int, int]
    hue: float
    sat: float
    val: float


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
    """Propose holds and colour clusters. Does not assign start, used, or finish."""
    if not isinstance(image, np.ndarray):
        raise TypeError("image must be a numpy array")
    prepared = cap_long_edge(_as_bgr_uint8(image))
    height, width = prepared.shape[:2]
    if height < MIN_SIDE_PX or width < MIN_SIDE_PX:
        raise ImageError(MSG_TOO_SMALL)
    blobs = _extract_blobs(prepared)
    if not blobs:
        return DetectionResult(holds=(), clusters=(), image_width=int(width), image_height=int(height))
    holds, clusters = _materialise(_cluster_by_hue(blobs))
    return DetectionResult(
        holds=holds,
        clusters=clusters,
        image_width=int(width),
        image_height=int(height),
    )


def _extract_blobs(bgr: np.ndarray) -> list[_Blob]:
    mask = _hold_mask(bgr)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    height, width = bgr.shape[:2]
    min_area = max(_MIN_AREA_PX, _MIN_AREA_FRAC * width * height)
    max_area = _MAX_AREA_FRAC * width * height
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    blobs: list[_Blob] = []
    for contour in contours:
        blob = _contour_blob(contour, hsv, min_area, max_area)
        if blob is not None:
            blobs.append(blob)
    blobs.sort(key=lambda item: (item["y"], item["x"]))
    return blobs


def _hold_mask(bgr: np.ndarray) -> np.ndarray:
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    a = lab[:, :, 1].astype(np.float32) - 128.0
    b = lab[:, :, 2].astype(np.float32) - 128.0
    chroma = np.sqrt(a * a + b * b)
    height, width = bgr.shape[:2]
    sigma = max(5.0, min(height, width) / 22.0)
    residual = chroma - cv2.GaussianBlur(chroma, (0, 0), sigmaX=sigma)
    value = hsv[:, :, 2]
    candidates = (
        (chroma >= _CHROMA_FLOOR)
        & (residual >= _RESIDUAL_FLOOR)
        & (value >= 25)
        & (value <= 250)
    )
    mask = np.where(candidates, 255, 0).astype(np.uint8)
    kernel_n = _odd(max(3, round(min(height, width) / 260)))
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kernel_n, kernel_n))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    return mask


def _contour_blob(
    contour: np.ndarray,
    hsv: np.ndarray,
    min_area: float,
    max_area: float,
) -> _Blob | None:
    area = float(cv2.contourArea(contour))
    if area < min_area or area > max_area:
        return None
    peri = cv2.arcLength(contour, True)
    if peri <= 1e-6:
        return None
    circularity = 4.0 * np.pi * area / (peri * peri)
    if circularity < _MIN_CIRCULARITY:
        return None
    x, y, bw, bh = cv2.boundingRect(contour)
    aspect = max(bw, bh) / float(max(min(bw, bh), 1))
    if aspect > _MAX_ASPECT:
        return None
    moments = cv2.moments(contour)
    if moments["m00"] <= 1e-6:
        return None
    colour = _contour_colour(contour, hsv)
    if colour is None:
        return None
    simple = cv2.approxPolyDP(contour, max(1.2, 0.01 * peri), True)
    points = tuple((int(pt[0][0]), int(pt[0][1])) for pt in simple)
    if len(points) < 3:
        return None
    return {
        "x": float(moments["m10"] / moments["m00"]),
        "y": float(moments["m01"] / moments["m00"]),
        "area": area,
        "contour": points,
        "bbox": (int(x), int(y), int(bw), int(bh)),
        "hue": colour["hue"],
        "sat": colour["sat"],
        "val": colour["val"],
    }


def _contour_colour(contour: np.ndarray, hsv: np.ndarray) -> dict[str, float] | None:
    mask = np.zeros(hsv.shape[:2], dtype=np.uint8)
    cv2.drawContours(mask, [contour], -1, 255, thickness=-1)
    inner = cv2.erode(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    sample = inner if np.any(inner) else mask
    hues = hsv[:, :, 0][sample > 0].astype(np.float64)
    sats = hsv[:, :, 1][sample > 0].astype(np.float64)
    vals = hsv[:, :, 2][sample > 0].astype(np.float64)
    if hues.size == 0:
        return None
    weights = np.clip(sats, 1.0, None)
    return {
        "hue": _wrap_hue(_circular_mean_hue(hues, weights)),
        "sat": float(np.average(sats, weights=weights)),
        "val": float(np.average(vals, weights=weights)),
    }


def _cluster_by_hue(blobs: list[_Blob]) -> list[list[_Blob]]:
    groups: list[list[_Blob]] = [[blob] for blob in blobs]
    while True:
        best_i = best_j = -1
        best_d = _HUE_MERGE
        hues = [_circular_mean_hue(np.array([item["hue"] for item in group])) for group in groups]
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                dist = _circular_hue_distance(hues[i], hues[j])
                if dist < best_d:
                    best_d = dist
                    best_i, best_j = i, j
        if best_i < 0:
            break
        merged = groups[best_i] + groups[best_j]
        groups = [group for k, group in enumerate(groups) if k != best_i and k != best_j]
        groups.append(merged)
    groups.sort(key=len, reverse=True)
    return groups


def _materialise(groups: list[list[_Blob]]) -> tuple[tuple[Hold, ...], tuple[ColourCluster, ...]]:
    holds: list[Hold] = []
    clusters: list[ColourCluster] = []
    hold_index = 0
    for cluster_index, group in enumerate(groups):
        cluster_id = f"c{cluster_index}"
        hues = np.array([blob["hue"] for blob in group], dtype=np.float64)
        sats = np.array([blob["sat"] for blob in group], dtype=np.float64)
        vals = np.array([blob["val"] for blob in group], dtype=np.float64)
        hue = _wrap_hue(_circular_mean_hue(hues))
        rgb = _hsv_to_rgb(hue, float(np.mean(sats)), float(np.mean(vals)))
        hold_ids: list[str] = []
        for blob in sorted(group, key=lambda item: (item["y"], item["x"])):
            hold_id = f"h{hold_index}"
            hold_index += 1
            hold_ids.append(hold_id)
            holds.append(_blob_to_hold(blob, hold_id, cluster_id))
        clusters.append(
            ColourCluster(
                id=cluster_id,
                hue=hue,
                rgb=rgb,
                hold_ids=tuple(hold_ids),
                hold_count=len(hold_ids),
            )
        )
    holds.sort(key=lambda hold: (hold.cy, hold.cx))
    return tuple(holds), tuple(clusters)


def _blob_to_hold(blob: _Blob, hold_id: str, cluster_id: str) -> Hold:
    bx, by, bw, bh = blob["bbox"]
    return Hold(
        id=hold_id,
        cx=float(blob["x"]),
        cy=float(blob["y"]),
        radius=float(np.sqrt(blob["area"] / np.pi)),
        hue=_wrap_hue(float(blob["hue"])),
        cluster_id=cluster_id,
        bbox=(float(bx), float(by), float(bw), float(bh)),
        contour=tuple((float(pt[0]), float(pt[1])) for pt in blob["contour"]),
    )


def _circular_mean_hue(hues: np.ndarray, weights: np.ndarray | None = None) -> float:
    if hues.size == 0:
        return 0.0
    ang = hues.astype(np.float64) * np.pi / 90.0
    if weights is None:
        weights = np.ones_like(ang)
    weights = weights.astype(np.float64)
    total = float(np.sum(weights))
    if total <= 1e-9:
        return 0.0
    sine = float(np.sum(np.sin(ang) * weights) / total)
    cosine = float(np.sum(np.cos(ang) * weights) / total)
    mean = np.arctan2(sine, cosine) * 90.0 / np.pi
    if mean < 0:
        mean += _HUE_PERIOD
    return float(mean)


def _circular_hue_distance(h1: float, h2: float) -> float:
    delta = abs(h1 - h2) % _HUE_PERIOD
    return min(delta, _HUE_PERIOD - delta)


def _wrap_hue(hue: float) -> float:
    wrapped = hue % _HUE_PERIOD
    if wrapped < 0:
        wrapped += _HUE_PERIOD
    if wrapped > OPENCV_HUE_MAX:
        wrapped = OPENCV_HUE_MIN
    return float(min(OPENCV_HUE_MAX, max(OPENCV_HUE_MIN, wrapped)))


def _hsv_to_rgb(hue: float, sat: float, val: float) -> tuple[int, int, int]:
    pixel = np.uint8(
        [[[int(round(hue)) % int(_HUE_PERIOD), int(np.clip(sat, 0, 255)), int(np.clip(val, 0, 255))]]]
    )
    bgr = cv2.cvtColor(pixel, cv2.COLOR_HSV2BGR)[0, 0]
    return int(bgr[2]), int(bgr[1]), int(bgr[0])


def _odd(value: int) -> int:
    value = max(3, int(value))
    return value if value % 2 == 1 else value + 1
