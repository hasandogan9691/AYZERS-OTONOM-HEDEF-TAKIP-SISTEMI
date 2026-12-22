"""Offline deterministic replay for tracking lifecycle validation."""

from __future__ import annotations

from dataclasses import dataclass

from .contracts import DetectionEvidence, TrackSnapshot
from .lifecycle import LifecycleConfig, TrackingEngine


@dataclass(frozen=True, slots=True)
class ReplayFrame:
    observed_monotonic_s: float
    detections: tuple[DetectionEvidence, ...]


@dataclass(frozen=True, slots=True)
class ReplayCycle:
    observed_monotonic_s: float
    snapshots: tuple[TrackSnapshot, ...]


@dataclass(frozen=True, slots=True)
class ReplayResult:
    cycles: tuple[ReplayCycle, ...]


def run_replay(
    frames: tuple[ReplayFrame, ...],
    *,
    config: LifecycleConfig | None = None,
) -> ReplayResult:
    """Run isolated frames through a fresh engine.

    Replays do not read cameras, networks, telemetry or flight systems.
    """

    engine = TrackingEngine(config)
    cycles: list[ReplayCycle] = []

    for frame in frames:
        snapshots = engine.step(
            frame.observed_monotonic_s,
            frame.detections,
        )
        cycles.append(
            ReplayCycle(
                observed_monotonic_s=frame.observed_monotonic_s,
                snapshots=snapshots,
            )
        )

    return ReplayResult(cycles=tuple(cycles))
