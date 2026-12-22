"""Deterministic lifecycle engine for anonymous visual tracks."""

from __future__ import annotations

import math
from dataclasses import dataclass

from .association import associate
from .contracts import (
    DetectionEvidence,
    TrackSnapshot,
    TrackState,
    validate_detection,
)


@dataclass(frozen=True, slots=True)
class LifecycleConfig:
    """Validated policy for one deterministic tracker instance."""

    minimum_iou: float = 0.3
    minimum_confirmations: int = 2
    stale_after_misses: int = 2
    stale_retention_cycles: int = 2
    require_same_class: bool = True

    def __post_init__(self) -> None:
        if (
            isinstance(self.minimum_iou, bool)
            or not isinstance(self.minimum_iou, (int, float))
            or not math.isfinite(self.minimum_iou)
            or not 0.0 <= self.minimum_iou <= 1.0
        ):
            raise ValueError("minimum_iou must be finite and between 0.0 and 1.0")
        if (
            isinstance(self.minimum_confirmations, bool)
            or not isinstance(self.minimum_confirmations, int)
            or self.minimum_confirmations < 1
        ):
            raise ValueError("minimum_confirmations must be a positive integer")
        if (
            isinstance(self.stale_after_misses, bool)
            or not isinstance(self.stale_after_misses, int)
            or self.stale_after_misses < 1
        ):
            raise ValueError("stale_after_misses must be a positive integer")
        if (
            isinstance(self.stale_retention_cycles, bool)
            or not isinstance(self.stale_retention_cycles, int)
            or self.stale_retention_cycles < 1
        ):
            raise ValueError("stale_retention_cycles must be a positive integer")
        if not isinstance(self.require_same_class, bool):
            raise ValueError("require_same_class must be boolean")


@dataclass(frozen=True, slots=True)
class _TrackRecord:
    snapshot: TrackSnapshot
    confirmation_count: int
    miss_count: int


class TrackingEngine:
    """Stateful but deterministic tracking lifecycle.

    The engine owns anonymous track continuity only. It produces no event,
    intent, navigation goal, payload command or flight command.
    """

    def __init__(self, config: LifecycleConfig | None = None) -> None:
        self._config = config or LifecycleConfig()
        self._records: dict[str, _TrackRecord] = {}
        self._next_track_sequence = 1
        self._last_cycle_monotonic_s: float | None = None

    @property
    def config(self) -> LifecycleConfig:
        return self._config

    def snapshots(self) -> tuple[TrackSnapshot, ...]:
        return tuple(
            self._records[track_id].snapshot
            for track_id in sorted(self._records)
        )

    def step(
        self,
        observed_monotonic_s: float,
        detections: tuple[DetectionEvidence, ...],
    ) -> tuple[TrackSnapshot, ...]:
        """Apply exactly one ordered observation cycle."""

        if (
            isinstance(observed_monotonic_s, bool)
            or not isinstance(observed_monotonic_s, (int, float))
            or not math.isfinite(observed_monotonic_s)
            or observed_monotonic_s < 0.0
        ):
            raise ValueError("observed_monotonic_s must be finite and non-negative")
        if (
            self._last_cycle_monotonic_s is not None
            and observed_monotonic_s <= self._last_cycle_monotonic_s
        ):
            raise ValueError("tracking cycles must have strictly increasing time")

        detection_ids: list[str] = []
        for detection in detections:
            validate_detection(detection)
            if detection.source.captured_monotonic_s != observed_monotonic_s:
                raise ValueError(
                    "detection timestamp must equal its tracking cycle timestamp"
                )
            detection_ids.append(detection.detection_id)
        if len(detection_ids) != len(set(detection_ids)):
            raise ValueError("detection identifiers must be unique within a cycle")

        active_records = tuple(
            record.snapshot
            for record in self._records.values()
            if record.snapshot.active
        )
        result = associate(
            active_records,
            detections,
            minimum_iou=self._config.minimum_iou,
            require_same_class=self._config.require_same_class,
        )
        detections_by_id = {
            detection.detection_id: detection
            for detection in detections
        }

        updated: dict[str, _TrackRecord] = {}

        for match in result.matches:
            prior = self._records[match.track_id]
            detection = detections_by_id[match.detection_id]
            confirmation_count = prior.confirmation_count + 1
            state = (
                TrackState.CONFIRMED
                if confirmation_count >= self._config.minimum_confirmations
                else TrackState.TENTATIVE
            )
            updated[match.track_id] = _TrackRecord(
                snapshot=TrackSnapshot(
                    track_id=match.track_id,
                    observed_monotonic_s=observed_monotonic_s,
                    first_seen_monotonic_s=(
                        prior.snapshot.first_seen_monotonic_s
                    ),
                    last_seen_monotonic_s=observed_monotonic_s,
                    state=state,
                    class_label=detection.class_label,
                    confidence=detection.confidence,
                    bbox=detection.bbox,
                    source_detection_id=detection.detection_id,
                ),
                confirmation_count=confirmation_count,
                miss_count=0,
            )

        for track_id, prior in sorted(self._records.items()):
            if track_id in updated:
                continue

            miss_count = prior.miss_count + 1
            if miss_count >= (
                self._config.stale_after_misses
                + self._config.stale_retention_cycles
            ):
                continue
            state = (
                TrackState.STALE
                if miss_count >= self._config.stale_after_misses
                else TrackState.LOST
            )
            updated[track_id] = _TrackRecord(
                snapshot=TrackSnapshot(
                    track_id=track_id,
                    observed_monotonic_s=observed_monotonic_s,
                    first_seen_monotonic_s=(
                        prior.snapshot.first_seen_monotonic_s
                    ),
                    last_seen_monotonic_s=prior.snapshot.last_seen_monotonic_s,
                    state=state,
                    class_label=prior.snapshot.class_label,
                    confidence=prior.snapshot.confidence,
                    bbox=prior.snapshot.bbox,
                    source_detection_id=(
                        prior.snapshot.source_detection_id
                    ),
                ),
                confirmation_count=prior.confirmation_count,
                miss_count=miss_count,
            )

        for detection_id in result.unmatched_detection_ids:
            detection = detections_by_id[detection_id]
            track_id = f"track-{self._next_track_sequence:06d}"
            self._next_track_sequence += 1
            state = (
                TrackState.CONFIRMED
                if self._config.minimum_confirmations == 1
                else TrackState.TENTATIVE
            )
            updated[track_id] = _TrackRecord(
                snapshot=TrackSnapshot(
                    track_id=track_id,
                    observed_monotonic_s=observed_monotonic_s,
                    first_seen_monotonic_s=observed_monotonic_s,
                    last_seen_monotonic_s=observed_monotonic_s,
                    state=state,
                    class_label=detection.class_label,
                    confidence=detection.confidence,
                    bbox=detection.bbox,
                    source_detection_id=detection.detection_id,
                ),
                confirmation_count=1,
                miss_count=0,
            )

        self._records = updated
        self._last_cycle_monotonic_s = observed_monotonic_s
        return self.snapshots()
