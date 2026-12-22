"""AYZERS target tracking contracts and deterministic runtime."""

from .association import (
    AssociationResult,
    Match,
    associate,
    intersection_over_union,
)
from .audit import AuditAction, AuditCapacityError, AuditLedger, AuditRecord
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
from .pipeline import (
    ProcessingResult,
    ProcessingStatus,
    TrackingPipeline,
)
from .replay import ReplayCycle, ReplayFrame, ReplayResult, run_replay
from .synthetic import SyntheticDetector, SyntheticObject

__all__ = [
    "AssociationResult",
    "AuditAction",
    "AuditCapacityError",
    "AuditLedger",
    "AuditRecord",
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
    "ProcessingResult",
    "ProcessingStatus",
    "ReplayCycle",
    "ReplayFrame",
    "ReplayResult",
    "SyntheticDetector",
    "SyntheticObject",
    "TrackSnapshot",
    "TrackState",
    "TrackingEngine",
    "TrackingPipeline",
    "associate",
    "intersection_over_union",
    "run_detector",
    "run_replay",
    "validate_detection",
    "validate_track",
]
