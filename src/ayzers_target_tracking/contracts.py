"""Pure data contracts for detection evidence and anonymous tracks."""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import StrEnum


class TrackState(StrEnum):
    """Lifecycle state of an anonymous visual track."""

    TENTATIVE = "TENTATIVE"
    CONFIRMED = "CONFIRMED"
    LOST = "LOST"
    STALE = "STALE"


@dataclass(frozen=True, slots=True)
class FrameSource:
    """Identity and geometry of one observed image frame."""

    sensor_id: str
    frame_id: str
    captured_monotonic_s: float
    width_px: int
    height_px: int


@dataclass(frozen=True, slots=True)
class BoundingBox:
    """Pixel-space bounding box using half-open geometry."""

    x_min_px: float
    y_min_px: float
    x_max_px: float
    y_max_px: float


@dataclass(frozen=True, slots=True)
class DetectionEvidence:
    """Model output treated only as evidence, never as a decision."""

    detection_id: str
    source: FrameSource
    class_label: str
    confidence: float
    bbox: BoundingBox
    model_id: str
    model_sha256: str


@dataclass(frozen=True, slots=True)
class TrackSnapshot:
    """Anonymous, read-only tracking snapshot."""

    track_id: str
    observed_monotonic_s: float
    first_seen_monotonic_s: float
    last_seen_monotonic_s: float
    state: TrackState
    class_label: str
    confidence: float
    bbox: BoundingBox
    source_detection_id: str

    @property
    def active(self) -> bool:
        return self.state in {TrackState.TENTATIVE, TrackState.CONFIRMED}


def _require_text(value: str, field_name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} cannot be empty")


def _require_finite(value: float, field_name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field_name} must be numeric")
    if not math.isfinite(value):
        raise ValueError(f"{field_name} must be finite")


def _validate_source(source: FrameSource) -> None:
    _require_text(source.sensor_id, "sensor_id")
    _require_text(source.frame_id, "frame_id")
    _require_finite(source.captured_monotonic_s, "captured_monotonic_s")
    if source.captured_monotonic_s < 0.0:
        raise ValueError("captured_monotonic_s cannot be negative")
    if isinstance(source.width_px, bool) or not isinstance(source.width_px, int):
        raise ValueError("width_px must be an integer")
    if isinstance(source.height_px, bool) or not isinstance(source.height_px, int):
        raise ValueError("height_px must be an integer")
    if source.width_px <= 0 or source.height_px <= 0:
        raise ValueError("frame dimensions must be positive")


def _validate_bbox(bbox: BoundingBox, source: FrameSource | None = None) -> None:
    values = (
        ("x_min_px", bbox.x_min_px),
        ("y_min_px", bbox.y_min_px),
        ("x_max_px", bbox.x_max_px),
        ("y_max_px", bbox.y_max_px),
    )
    for name, value in values:
        _require_finite(value, name)

    if bbox.x_min_px < 0.0 or bbox.y_min_px < 0.0:
        raise ValueError("bounding-box minimum coordinates cannot be negative")
    if bbox.x_max_px <= bbox.x_min_px or bbox.y_max_px <= bbox.y_min_px:
        raise ValueError("bounding-box geometry must have positive area")
    if source is not None:
        if bbox.x_max_px > source.width_px or bbox.y_max_px > source.height_px:
            raise ValueError("bounding box must remain inside its source frame")


def _validate_confidence(confidence: float) -> None:
    _require_finite(confidence, "confidence")
    if not 0.0 <= confidence <= 1.0:
        raise ValueError("confidence must be between 0.0 and 1.0")


def validate_detection(evidence: DetectionEvidence) -> None:
    """Reject incomplete, non-finite or geometrically invalid evidence."""

    _require_text(evidence.detection_id, "detection_id")
    _require_text(evidence.class_label, "class_label")
    _require_text(evidence.model_id, "model_id")
    _require_text(evidence.model_sha256, "model_sha256")
    if len(evidence.model_sha256) != 64 or any(
        character not in "0123456789abcdefABCDEF"
        for character in evidence.model_sha256
    ):
        raise ValueError("model_sha256 must contain exactly 64 hexadecimal characters")
    _validate_source(evidence.source)
    _validate_confidence(evidence.confidence)
    _validate_bbox(evidence.bbox, evidence.source)


def validate_track(track: TrackSnapshot) -> None:
    """Reject ambiguous lifecycle, time or geometry state."""

    _require_text(track.track_id, "track_id")
    _require_text(track.class_label, "class_label")
    _require_text(track.source_detection_id, "source_detection_id")
    if not isinstance(track.state, TrackState):
        raise ValueError("state must be a TrackState")

    for name, value in (
        ("observed_monotonic_s", track.observed_monotonic_s),
        ("first_seen_monotonic_s", track.first_seen_monotonic_s),
        ("last_seen_monotonic_s", track.last_seen_monotonic_s),
    ):
        _require_finite(value, name)
        if value < 0.0:
            raise ValueError(f"{name} cannot be negative")

    if track.first_seen_monotonic_s > track.last_seen_monotonic_s:
        raise ValueError("first_seen_monotonic_s cannot exceed last_seen_monotonic_s")
    if track.last_seen_monotonic_s > track.observed_monotonic_s:
        raise ValueError("last_seen_monotonic_s cannot exceed observation time")

    _validate_confidence(track.confidence)
    _validate_bbox(track.bbox)
