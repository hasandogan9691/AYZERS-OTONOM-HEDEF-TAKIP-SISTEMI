"""AYZERS target tracking contracts and deterministic runtime."""

from .association import (
    AssociationResult,
    Match,
    associate,
    intersection_over_union,
)
from .contracts import (
    BoundingBox,
    DetectionEvidence,
    FrameSource,
    TrackSnapshot,
    TrackState,
    validate_detection,
    validate_track,
)
from .detector import DetectorAdapter, run_detector
from .ingestion import (
    BoundedFrameQueue,
    FrameEnvelope,
    IngestionConfig,
    IngestionDecision,
    IngestionStatus,
)
from .lifecycle import LifecycleConfig, TrackingEngine
from .replay import ReplayCycle, ReplayFrame, ReplayResult, run_replay

__all__ = [
    "AssociationResult",
    "BoundedFrameQueue",
    "BoundingBox",
    "DetectionEvidence",
    "DetectorAdapter",
    "FrameEnvelope",
    "FrameSource",
    "IngestionConfig",
    "IngestionDecision",
    "IngestionStatus",
    "LifecycleConfig",
    "Match",
    "ReplayCycle",
    "ReplayFrame",
    "ReplayResult",
    "TrackSnapshot",
    "TrackState",
    "TrackingEngine",
    "associate",
    "intersection_over_union",
    "run_detector",
    "run_replay",
    "validate_detection",
    "validate_track",
]
