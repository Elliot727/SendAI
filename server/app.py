"""FastAPI app: detect, plan, and the gym UI."""

from __future__ import annotations

import base64
from pathlib import Path
from typing import Literal

import cv2
import numpy as np
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from sendai.detect import (
    MAX_DECODE_BYTES,
    MSG_HEIC,
    ImageError,
    ImageTooLargeError,
    UnsupportedImageError,
    decode_image,
    is_heic,
)
from sendai.pipeline import PlanError, detect, plan
from sendai.types import Climber, ConfirmedHold, Hold, HoldRole, ReachAs

WEB_DIST = Path(__file__).resolve().parent.parent / "web" / "dist"

app = FastAPI(title="SendAI", version="0.1.0")


class HoldIn(BaseModel):
    id: str
    cx: float
    cy: float
    radius: float
    hue: float = 0.0
    cluster_id: str = "manual"
    bbox: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)
    contour: list[tuple[float, float]] = Field(default_factory=list)
    role: HoldRole


class ClimberIn(BaseModel):
    height_cm: float
    grade: str
    ape_index_cm: float | None = None
    wingspan_cm: float | None = None
    reach_as: ReachAs = "ape_index"


class ScaleCueIn(BaseModel):
    cue_a: tuple[float, float] | None = None
    cue_b: tuple[float, float] | None = None
    cue_length_cm: float | None = None


class PlanRequest(BaseModel):
    holds: list[HoldIn]
    climber: ClimberIn
    scale: ScaleCueIn = Field(default_factory=ScaleCueIn)


class HoldOut(BaseModel):
    id: str
    cx: float
    cy: float
    radius: float
    hue: float
    cluster_id: str
    bbox: tuple[float, float, float, float]
    contour: list[tuple[float, float]]


class ClusterOut(BaseModel):
    id: str
    hue: float
    rgb: tuple[int, int, int]
    hold_ids: list[str]
    hold_count: int


class DetectResponse(BaseModel):
    holds: list[HoldOut]
    clusters: list[ClusterOut]
    image_width: int
    image_height: int
    preview_jpeg: str


def encode_working_jpeg(image: np.ndarray, quality: int = 88) -> str:
    """JPEG of the EXIF-oriented, long-edge-capped working bitmap.

    Overlay coordinates are in this photo space. The gym UI must render this
    preview, not the original upload, or rings miss the holds.
    """
    prepared = np.ascontiguousarray(image)
    ok, encoded = cv2.imencode(".jpg", prepared, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    if not ok:
        raise ImageError("Could not encode the wall photo.")
    return base64.b64encode(encoded.tobytes()).decode("ascii")


class MoveOut(BaseModel):
    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)
    index: int
    hold_id: str
    limb: str
    style: str
    grip: str
    from_hold_id: str | None
    distance_cm: float
    text: str = Field(serialization_alias="copy", validation_alias="copy")


class EnvelopeOut(BaseModel):
    height_cm: float
    wingspan_cm: float
    max_reach_cm: float
    comfortable_reach_cm: float
    grade: str
    grade_factor: float


class ScaleOut(BaseModel):
    cm_per_px: float
    source: Literal["cue", "hold_width"]
    cue_a: tuple[float, float] | None
    cue_b: tuple[float, float] | None
    cue_length_cm: float | None


class PlanResponse(BaseModel):
    moves: list[MoveOut]
    start_hold_ids: list[str]
    finish_hold_id: str | None
    used_hold_ids: list[str]
    scale: ScaleOut
    envelope: EnvelopeOut


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


_HEIC_TYPES = frozenset({"image/heic", "image/heif", "image/heic-sequence"})


def _content_type(upload: UploadFile) -> str:
    raw = (upload.content_type or "").split(";", 1)[0].strip().lower()
    return raw


@app.post("/api/detect", response_model=DetectResponse)
async def api_detect(file: UploadFile = File(...)) -> DetectResponse:
    media = _content_type(file)
    if media in _HEIC_TYPES:
        raise HTTPException(status_code=415, detail=MSG_HEIC)
    if media and media not in {"application/octet-stream", "binary/octet-stream"} and not media.startswith(
        "image/"
    ):
        raise HTTPException(status_code=415, detail="Upload a wall photo.")
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Upload a wall photo.")
    if len(data) > MAX_DECODE_BYTES or is_heic(data):
        if is_heic(data):
            raise HTTPException(status_code=415, detail=MSG_HEIC)
        raise HTTPException(status_code=413, detail="Photo exceeds 16 MB.")
    try:
        image = decode_image(data)
        result = detect(image)
        preview_jpeg = encode_working_jpeg(image)
    except ImageTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except UnsupportedImageError as exc:
        raise HTTPException(status_code=415, detail=str(exc)) from exc
    except ImageError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return DetectResponse(
        holds=[
            HoldOut(
                id=hold.id,
                cx=hold.cx,
                cy=hold.cy,
                radius=hold.radius,
                hue=hold.hue,
                cluster_id=hold.cluster_id,
                bbox=hold.bbox,
                contour=list(hold.contour),
            )
            for hold in result.holds
        ],
        clusters=[
            ClusterOut(
                id=cluster.id,
                hue=cluster.hue,
                rgb=cluster.rgb,
                hold_ids=list(cluster.hold_ids),
                hold_count=cluster.hold_count,
            )
            for cluster in result.clusters
        ],
        image_width=result.image_width,
        image_height=result.image_height,
        preview_jpeg=preview_jpeg,
    )


@app.post("/api/plan", response_model=PlanResponse)
def api_plan(body: PlanRequest) -> PlanResponse:
    confirmed = [
        ConfirmedHold(
            hold=Hold(
                id=item.id,
                cx=item.cx,
                cy=item.cy,
                radius=item.radius,
                hue=item.hue,
                cluster_id=item.cluster_id,
                bbox=item.bbox,
                contour=tuple((float(p[0]), float(p[1])) for p in item.contour),
            ),
            role=item.role,
        )
        for item in body.holds
    ]
    climber = Climber(
        height_cm=body.climber.height_cm,
        grade=body.climber.grade,
        ape_index_cm=body.climber.ape_index_cm,
        wingspan_cm=body.climber.wingspan_cm,
        reach_as=body.climber.reach_as,
    )
    cue_a = body.scale.cue_a
    cue_b = body.scale.cue_b
    try:
        result = plan(
            confirmed,
            climber,
            cue_a=cue_a,
            cue_b=cue_b,
            cue_length_cm=body.scale.cue_length_cm,
        )
    except PlanError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return PlanResponse(
        moves=[
            MoveOut(
                index=move.index,
                hold_id=move.hold_id,
                limb=move.limb,
                style=move.style,
                grip=move.grip,
                from_hold_id=move.from_hold_id,
                distance_cm=move.distance_cm,
                text=move.copy,
            )
            for move in result.moves
        ],
        start_hold_ids=list(result.sequence.start_hold_ids),
        finish_hold_id=result.sequence.finish_hold_id,
        used_hold_ids=list(result.used_hold_ids),
        scale=ScaleOut(
            cm_per_px=result.scale.cm_per_px,
            source=result.scale.source,
            cue_a=result.scale.cue_a,
            cue_b=result.scale.cue_b,
            cue_length_cm=result.scale.cue_length_cm,
        ),
        envelope=EnvelopeOut(
            height_cm=result.envelope.height_cm,
            wingspan_cm=result.envelope.wingspan_cm,
            max_reach_cm=result.envelope.max_reach_cm,
            comfortable_reach_cm=result.envelope.comfortable_reach_cm,
            grade=result.envelope.grade,
            grade_factor=result.envelope.grade_factor,
        ),
    )


_assets = WEB_DIST / "assets"
if _assets.is_dir():
    app.mount("/assets", StaticFiles(directory=_assets), name="assets")

if WEB_DIST.is_dir():

    @app.get("/{path:path}")
    def spa(path: str) -> FileResponse:
        candidate = (WEB_DIST / path).resolve()
        if path and candidate.is_file() and WEB_DIST in candidate.parents:
            return FileResponse(candidate)
        index = WEB_DIST / "index.html"
        if not index.is_file():
            raise HTTPException(status_code=404, detail="UI is not built.")
        return FileResponse(index)
