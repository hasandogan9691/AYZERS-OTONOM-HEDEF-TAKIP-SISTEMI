"""Deterministic synthetic detector for offline end-to-end tests."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Mapping

from .contracts import BoundingBox, DetectionEvidence
from .ingestion import FrameEnvelope


@dataclass(frozen=True, slots=True)
class SyntheticObject:
    """One annotated object in a synthetic frame."""

    object_id: str
    class_label: str
    confidence: float
    bbox: BoundingBox


class SyntheticDetector:
    """Convert registered synthetic annotations into detection evidence."""

    detector_id = "ayzers-synthetic-detector-v1"
    _model_sha256 = hashlib.sha256(
        detector_id.encode("utf-8")
    ).hexdigest()

    def __init__(
        self,
        scenes: Mapping[str, tuple[SyntheticObject, ...]],
    ) -> None:
        self._scenes = {
            payload_ref: tuple(objects)
            for payload_ref, objects in scenes.items()
        }

    def detect(
        self,
        frame: FrameEnvelope,
    ) -> tuple[DetectionEvidence, ...]:
        if frame.payload_ref not in self._scenes:
            raise ValueError("synthetic payload_ref is not registered")

        objects = self._scenes[frame.payload_ref]
        object_ids = [item.object_id for item in objects]
        if len(object_ids) != len(set(object_ids)):
            raise ValueError(
                "synthetic object identifiers must be unique per frame"
            )

        detections: list[DetectionEvidence] = []
        for item in sorted(objects, key=lambda value: value.object_id):
            if not isinstance(item.object_id, str) or not item.object_id.strip():
                raise ValueError("synthetic object_id cannot be empty")
            detections.append(
                DetectionEvidence(
                    detection_id=(
                        f"{frame.source.frame_id}:{item.object_id}"
                    ),
                    source=frame.source,
                    class_label=item.class_label,
                    confidence=item.confidence,
                    bbox=item.bbox,
                    model_id=self.detector_id,
                    model_sha256=self._model_sha256,
                )
            )
        return tuple(detections)
