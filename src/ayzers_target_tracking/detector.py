"""Model-independent detector boundary with output validation."""

from __future__ import annotations

from typing import Protocol

from .contracts import DetectionEvidence, validate_detection
from .ingestion import FrameEnvelope


class DetectorAdapter(Protocol):
    """A detector observes one accepted frame and returns evidence only."""

    @property
    def detector_id(self) -> str:
        ...

    def detect(
        self,
        frame: FrameEnvelope,
    ) -> tuple[DetectionEvidence, ...]:
        ...


def run_detector(
    adapter: DetectorAdapter,
    frame: FrameEnvelope,
) -> tuple[DetectionEvidence, ...]:
    """Run an adapter and reject malformed or cross-frame output."""

    detector_id = adapter.detector_id
    if not isinstance(detector_id, str) or not detector_id.strip():
        raise ValueError("detector_id cannot be empty")

    detections = adapter.detect(frame)
    if not isinstance(detections, tuple):
        raise ValueError("detector output must be an immutable tuple")

    identifiers: list[str] = []
    for evidence in detections:
        if not isinstance(evidence, DetectionEvidence):
            raise ValueError("detector output must contain DetectionEvidence")
        validate_detection(evidence)
        if evidence.source != frame.source:
            raise ValueError(
                "detector evidence source must equal the observed frame source"
            )
        identifiers.append(evidence.detection_id)

    if len(identifiers) != len(set(identifiers)):
        raise ValueError("detector output identifiers must be unique")

    return detections
