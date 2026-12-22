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
from .lifecycle import LifecycleConfig, TrackingEngine
from .replay import ReplayCycle, ReplayFrame, ReplayResult, run_replay

__all__ = [
    "AssociationResult",
    "BoundingBox",
    "DetectionEvidence",
    "FrameSource",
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
    "run_replay",
    "validate_detection",
    "validate_track",
]
