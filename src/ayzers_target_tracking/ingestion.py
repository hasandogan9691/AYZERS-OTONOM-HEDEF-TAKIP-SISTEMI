"""Bounded metadata-only frame ingestion with explicit rejection reasons."""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass
from enum import StrEnum

from .contracts import FrameSource


class IngestionStatus(StrEnum):
    ACCEPTED = "ACCEPTED"
    REJECTED_STALE = "REJECTED_STALE"
    REJECTED_OUT_OF_ORDER = "REJECTED_OUT_OF_ORDER"
    REJECTED_DUPLICATE = "REJECTED_DUPLICATE"
    REJECTED_FULL = "REJECTED_FULL"


@dataclass(frozen=True, slots=True)
class FrameEnvelope:
    """Reference to an image frame without embedding image bytes."""

    source: FrameSource
    payload_ref: str
    received_monotonic_s: float


@dataclass(frozen=True, slots=True)
class IngestionDecision:
    status: IngestionStatus
    sensor_id: str
    frame_id: str
    queue_size: int


@dataclass(frozen=True, slots=True)
class IngestionConfig:
    capacity: int = 4
    maximum_age_s: float = 0.5
    replay_window_size: int = 1024

    def __post_init__(self) -> None:
        if (
            isinstance(self.capacity, bool)
            or not isinstance(self.capacity, int)
            or self.capacity < 1
        ):
            raise ValueError("capacity must be a positive integer")
        if (
            isinstance(self.replay_window_size, bool)
            or not isinstance(self.replay_window_size, int)
            or self.replay_window_size < 1
        ):
            raise ValueError("replay_window_size must be a positive integer")
        if (
            isinstance(self.maximum_age_s, bool)
            or not isinstance(self.maximum_age_s, (int, float))
            or not math.isfinite(self.maximum_age_s)
            or self.maximum_age_s < 0.0
        ):
            raise ValueError("maximum_age_s must be finite and non-negative")


class BoundedFrameQueue:
    """Reject-new bounded queue; it never silently drops accepted frames."""

    def __init__(self, config: IngestionConfig | None = None) -> None:
        self._config = config or IngestionConfig()
        self._queue: deque[FrameEnvelope] = deque()
        self._accepted_keys: set[tuple[str, str]] = set()
        self._accepted_key_order: deque[tuple[str, str]] = deque()
        self._last_accepted_time_by_sensor: dict[str, float] = {}

    @property
    def config(self) -> IngestionConfig:
        return self._config

    def __len__(self) -> int:
        return len(self._queue)

    @property
    def replay_history_size(self) -> int:
        return len(self._accepted_keys)

    def submit(self, envelope: FrameEnvelope) -> IngestionDecision:
        self._validate_envelope(envelope)
        source = envelope.source
        key = (source.sensor_id, source.frame_id)

        if key in self._accepted_keys:
            return self._decision(IngestionStatus.REJECTED_DUPLICATE, source)

        last_time = self._last_accepted_time_by_sensor.get(
            source.sensor_id
        )
        if (
            last_time is not None
            and source.captured_monotonic_s <= last_time
        ):
            return self._decision(
                IngestionStatus.REJECTED_OUT_OF_ORDER,
                source,
            )

        age_s = (
            envelope.received_monotonic_s
            - source.captured_monotonic_s
        )
        if age_s < 0.0:
            return self._decision(
                IngestionStatus.REJECTED_OUT_OF_ORDER,
                source,
            )
        if age_s > self._config.maximum_age_s:
            return self._decision(IngestionStatus.REJECTED_STALE, source)

        if len(self._queue) >= self._config.capacity:
            return self._decision(IngestionStatus.REJECTED_FULL, source)

        self._queue.append(envelope)
        self._accepted_keys.add(key)
        self._accepted_key_order.append(key)
        while (
            len(self._accepted_key_order)
            > self._config.replay_window_size
        ):
            expired_key = self._accepted_key_order.popleft()
            self._accepted_keys.discard(expired_key)
        self._last_accepted_time_by_sensor[source.sensor_id] = (
            source.captured_monotonic_s
        )
        return self._decision(IngestionStatus.ACCEPTED, source)

    def peek(self) -> FrameEnvelope | None:
        if not self._queue:
            return None
        return self._queue[0]

    def pop(self) -> FrameEnvelope | None:
        if not self._queue:
            return None
        return self._queue.popleft()

    def _decision(
        self,
        status: IngestionStatus,
        source: FrameSource,
    ) -> IngestionDecision:
        return IngestionDecision(
            status=status,
            sensor_id=source.sensor_id,
            frame_id=source.frame_id,
            queue_size=len(self._queue),
        )

    @staticmethod
    def _validate_envelope(envelope: FrameEnvelope) -> None:
        source = envelope.source
        if not isinstance(source.sensor_id, str) or not source.sensor_id.strip():
            raise ValueError("sensor_id cannot be empty")
        if not isinstance(source.frame_id, str) or not source.frame_id.strip():
            raise ValueError("frame_id cannot be empty")
        if not isinstance(envelope.payload_ref, str) or not envelope.payload_ref.strip():
            raise ValueError("payload_ref cannot be empty")
        for name, value in (
            ("captured_monotonic_s", source.captured_monotonic_s),
            ("received_monotonic_s", envelope.received_monotonic_s),
        ):
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or value < 0.0
            ):
                raise ValueError(f"{name} must be finite and non-negative")
        if (
            isinstance(source.width_px, bool)
            or not isinstance(source.width_px, int)
            or isinstance(source.height_px, bool)
            or not isinstance(source.height_px, int)
            or source.width_px <= 0
            or source.height_px <= 0
        ):
            raise ValueError("frame dimensions must be positive integers")
