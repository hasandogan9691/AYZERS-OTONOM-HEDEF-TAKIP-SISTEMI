"""Fail-closed processing pipeline without flight-system authority."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .audit import AuditAction, AuditLedger, AuditRecord
from .contracts import DetectionEvidence, TrackSnapshot
from .detector import DetectorAdapter, run_detector
from .ingestion import (
    BoundedFrameQueue,
    FrameEnvelope,
    IngestionDecision,
)
from .lifecycle import TrackingEngine


class ProcessingStatus(StrEnum):
    PROCESSED = "PROCESSED"
    REJECTED = "REJECTED"
    NO_FRAME = "NO_FRAME"


@dataclass(frozen=True, slots=True)
class ProcessingResult:
    status: ProcessingStatus
    sensor_id: str | None
    frame_id: str | None
    detections: tuple[DetectionEvidence, ...]
    tracks: tuple[TrackSnapshot, ...]
    audit_record: AuditRecord | None


class TrackingPipeline:
    """Join bounded ingestion, detector evidence and track lifecycle."""

    def __init__(
        self,
        *,
        queue: BoundedFrameQueue,
        detector: DetectorAdapter,
        engine: TrackingEngine,
        audit: AuditLedger | None = None,
    ) -> None:
        self._queue = queue
        self._detector = detector
        self._engine = engine
        self._audit = audit if audit is not None else AuditLedger()

    @property
    def audit(self) -> AuditLedger:
        return self._audit

    def submit(self, frame: FrameEnvelope) -> IngestionDecision:
        self._audit.ensure_capacity()
        decision = self._queue.submit(frame)
        self._audit.append(
            action=AuditAction.INGESTION,
            outcome=decision.status.value,
            sensor_id=decision.sensor_id,
            frame_id=decision.frame_id,
            captured_monotonic_s=frame.source.captured_monotonic_s,
        )
        return decision

    def process_next(self) -> ProcessingResult:
        frame = self._queue.peek()
        if frame is None:
            return ProcessingResult(
                status=ProcessingStatus.NO_FRAME,
                sensor_id=None,
                frame_id=None,
                detections=(),
                tracks=self._engine.snapshots(),
                audit_record=None,
            )

        self._audit.ensure_capacity()
        frame = self._queue.pop()
        if frame is None:
            raise RuntimeError("queued frame disappeared before processing")

        detections: tuple[DetectionEvidence, ...] = ()
        try:
            detections = run_detector(self._detector, frame)
            tracks = self._engine.step(
                frame.source.captured_monotonic_s,
                detections,
            )
        except Exception as error:
            tracks = self._engine.snapshots()
            record = self._audit.append(
                action=AuditAction.PROCESSING,
                outcome=ProcessingStatus.REJECTED.value,
                sensor_id=frame.source.sensor_id,
                frame_id=frame.source.frame_id,
                captured_monotonic_s=(
                    frame.source.captured_monotonic_s
                ),
                detection_count=len(detections),
                track_count=len(tracks),
                error_code=type(error).__name__,
            )
            return ProcessingResult(
                status=ProcessingStatus.REJECTED,
                sensor_id=frame.source.sensor_id,
                frame_id=frame.source.frame_id,
                detections=(),
                tracks=tracks,
                audit_record=record,
            )

        record = self._audit.append(
            action=AuditAction.PROCESSING,
            outcome=ProcessingStatus.PROCESSED.value,
            sensor_id=frame.source.sensor_id,
            frame_id=frame.source.frame_id,
            captured_monotonic_s=frame.source.captured_monotonic_s,
            detection_count=len(detections),
            track_count=len(tracks),
        )
        return ProcessingResult(
            status=ProcessingStatus.PROCESSED,
            sensor_id=frame.source.sensor_id,
            frame_id=frame.source.frame_id,
            detections=detections,
            tracks=tracks,
            audit_record=record,
        )
