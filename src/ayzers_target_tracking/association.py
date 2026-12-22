"""Deterministic, command-free association of detections to anonymous tracks."""

from __future__ import annotations

import math
from dataclasses import dataclass

from .contracts import (
    BoundingBox,
    DetectionEvidence,
    TrackSnapshot,
    validate_detection,
    validate_track,
)


@dataclass(frozen=True, slots=True)
class Match:
    """One accepted one-to-one track/detection association."""

    track_id: str
    detection_id: str
    iou: float


@dataclass(frozen=True, slots=True)
class AssociationResult:
    """Immutable result of a single association cycle."""

    matches: tuple[Match, ...]
    unmatched_track_ids: tuple[str, ...]
    unmatched_detection_ids: tuple[str, ...]


def intersection_over_union(left: BoundingBox, right: BoundingBox) -> float:
    """Return finite IoU for two already pixel-space boxes."""

    intersection_width = max(
        0.0,
        min(left.x_max_px, right.x_max_px)
        - max(left.x_min_px, right.x_min_px),
    )
    intersection_height = max(
        0.0,
        min(left.y_max_px, right.y_max_px)
        - max(left.y_min_px, right.y_min_px),
    )
    intersection_area = intersection_width * intersection_height

    left_area = (
        (left.x_max_px - left.x_min_px)
        * (left.y_max_px - left.y_min_px)
    )
    right_area = (
        (right.x_max_px - right.x_min_px)
        * (right.y_max_px - right.y_min_px)
    )
    union_area = left_area + right_area - intersection_area

    if union_area <= 0.0:
        return 0.0

    value = intersection_area / union_area
    if not math.isfinite(value):
        raise ValueError("IoU calculation must remain finite")
    return value


def associate(
    tracks: tuple[TrackSnapshot, ...],
    detections: tuple[DetectionEvidence, ...],
    *,
    minimum_iou: float,
    require_same_class: bool = True,
) -> AssociationResult:
    """Associate a cycle with deterministic global greedy matching.

    This function produces no intent or command. It accepts only active tracks,
    validates every input, rejects duplicate identifiers, and uses stable
    lexical tie-breaking after descending IoU.
    """

    if (
        isinstance(minimum_iou, bool)
        or not isinstance(minimum_iou, (int, float))
        or not math.isfinite(minimum_iou)
        or not 0.0 <= minimum_iou <= 1.0
    ):
        raise ValueError("minimum_iou must be finite and between 0.0 and 1.0")
    if not isinstance(require_same_class, bool):
        raise ValueError("require_same_class must be boolean")

    track_ids: list[str] = []
    for track in tracks:
        validate_track(track)
        if not track.active:
            raise ValueError("association accepts only active tracks")
        track_ids.append(track.track_id)

    detection_ids: list[str] = []
    for detection in detections:
        validate_detection(detection)
        detection_ids.append(detection.detection_id)

    if len(track_ids) != len(set(track_ids)):
        raise ValueError("track identifiers must be unique")
    if len(detection_ids) != len(set(detection_ids)):
        raise ValueError("detection identifiers must be unique")

    candidates: list[tuple[float, str, str]] = []
    detections_by_id = {
        detection.detection_id: detection
        for detection in detections
    }

    for track in tracks:
        for detection in detections:
            if require_same_class and track.class_label != detection.class_label:
                continue
            iou = intersection_over_union(track.bbox, detection.bbox)
            if iou >= minimum_iou:
                candidates.append(
                    (-iou, track.track_id, detection.detection_id)
                )

    candidates.sort()

    matched_track_ids: set[str] = set()
    matched_detection_ids: set[str] = set()
    matches: list[Match] = []

    for negative_iou, track_id, detection_id in candidates:
        if track_id in matched_track_ids:
            continue
        if detection_id in matched_detection_ids:
            continue

        detection = detections_by_id[detection_id]
        if detection.source.captured_monotonic_s < 0.0:
            raise ValueError("detection timestamp cannot be negative")

        matched_track_ids.add(track_id)
        matched_detection_ids.add(detection_id)
        matches.append(
            Match(
                track_id=track_id,
                detection_id=detection_id,
                iou=-negative_iou,
            )
        )

    matches.sort(key=lambda item: (item.track_id, item.detection_id))

    return AssociationResult(
        matches=tuple(matches),
        unmatched_track_ids=tuple(
            sorted(set(track_ids) - matched_track_ids)
        ),
        unmatched_detection_ids=tuple(
            sorted(set(detection_ids) - matched_detection_ids)
        ),
    )
