"""AYZERS target tracking contracts and deterministic association."""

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

__all__ = [
    "AssociationResult",
    "BoundingBox",
    "DetectionEvidence",
    "FrameSource",
    "Match",
    "TrackSnapshot",
    "TrackState",
    "associate",
    "intersection_over_union",
    "validate_detection",
    "validate_track",
]
