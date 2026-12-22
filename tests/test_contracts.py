import math
import unittest

from ayzers_target_tracking import (
    BoundingBox,
    DetectionEvidence,
    FrameSource,
    TrackSnapshot,
    TrackState,
    validate_detection,
    validate_track,
)


MODEL_SHA = "a" * 64


def valid_source() -> FrameSource:
    return FrameSource("camera-front", "frame-0001", 12.5, 1280, 720)


def valid_detection() -> DetectionEvidence:
    return DetectionEvidence(
        detection_id="det-1",
        source=valid_source(),
        class_label="aircraft",
        confidence=0.91,
        bbox=BoundingBox(100.0, 80.0, 260.0, 220.0),
        model_id="detector-sim-v1",
        model_sha256=MODEL_SHA,
    )


def valid_track(state: TrackState = TrackState.CONFIRMED) -> TrackSnapshot:
    return TrackSnapshot(
        track_id="track-1",
        observed_monotonic_s=15.0,
        first_seen_monotonic_s=10.0,
        last_seen_monotonic_s=14.9,
        state=state,
        class_label="aircraft",
        confidence=0.88,
        bbox=BoundingBox(105.0, 82.0, 265.0, 222.0),
        source_detection_id="det-1",
    )


class DetectionContractTests(unittest.TestCase):
    def test_valid_detection_is_accepted(self) -> None:
        validate_detection(valid_detection())

    def test_out_of_frame_box_is_rejected(self) -> None:
        detection = valid_detection()
        invalid = DetectionEvidence(
            detection.detection_id,
            detection.source,
            detection.class_label,
            detection.confidence,
            BoundingBox(100.0, 80.0, 1300.0, 220.0),
            detection.model_id,
            detection.model_sha256,
        )
        with self.assertRaises(ValueError):
            validate_detection(invalid)

    def test_non_finite_confidence_is_rejected(self) -> None:
        detection = valid_detection()
        invalid = DetectionEvidence(
            detection.detection_id,
            detection.source,
            detection.class_label,
            math.nan,
            detection.bbox,
            detection.model_id,
            detection.model_sha256,
        )
        with self.assertRaises(ValueError):
            validate_detection(invalid)

    def test_unqualified_model_hash_is_rejected(self) -> None:
        detection = valid_detection()
        invalid = DetectionEvidence(
            detection.detection_id,
            detection.source,
            detection.class_label,
            detection.confidence,
            detection.bbox,
            detection.model_id,
            "unknown",
        )
        with self.assertRaises(ValueError):
            validate_detection(invalid)


class TrackContractTests(unittest.TestCase):
    def test_valid_track_is_accepted(self) -> None:
        validate_track(valid_track())

    def test_lost_track_is_not_active(self) -> None:
        track = valid_track(TrackState.LOST)
        validate_track(track)
        self.assertFalse(track.active)

    def test_confirmed_track_is_active(self) -> None:
        track = valid_track(TrackState.CONFIRMED)
        validate_track(track)
        self.assertTrue(track.active)

    def test_reversed_lifecycle_time_is_rejected(self) -> None:
        track = valid_track()
        invalid = TrackSnapshot(
            track.track_id,
            track.observed_monotonic_s,
            16.0,
            track.last_seen_monotonic_s,
            track.state,
            track.class_label,
            track.confidence,
            track.bbox,
            track.source_detection_id,
        )
        with self.assertRaises(ValueError):
            validate_track(invalid)


if __name__ == "__main__":
    unittest.main()
