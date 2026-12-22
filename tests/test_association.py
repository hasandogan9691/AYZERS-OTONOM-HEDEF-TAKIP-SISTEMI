import unittest

from ayzers_target_tracking import (
    BoundingBox,
    DetectionEvidence,
    FrameSource,
    TrackSnapshot,
    TrackState,
    associate,
    intersection_over_union,
)


MODEL_SHA = "b" * 64


def detection(
    detection_id: str,
    bbox: BoundingBox,
    class_label: str = "aircraft",
) -> DetectionEvidence:
    return DetectionEvidence(
        detection_id=detection_id,
        source=FrameSource(
            sensor_id="camera-front",
            frame_id="frame-42",
            captured_monotonic_s=42.0,
            width_px=640,
            height_px=480,
        ),
        class_label=class_label,
        confidence=0.9,
        bbox=bbox,
        model_id="synthetic-detector-v1",
        model_sha256=MODEL_SHA,
    )


def track(
    track_id: str,
    bbox: BoundingBox,
    class_label: str = "aircraft",
    state: TrackState = TrackState.CONFIRMED,
) -> TrackSnapshot:
    return TrackSnapshot(
        track_id=track_id,
        observed_monotonic_s=42.0,
        first_seen_monotonic_s=40.0,
        last_seen_monotonic_s=41.9,
        state=state,
        class_label=class_label,
        confidence=0.85,
        bbox=bbox,
        source_detection_id="prior-" + track_id,
    )


class IoUTests(unittest.TestCase):
    def test_identical_boxes_have_one_iou(self) -> None:
        box = BoundingBox(10.0, 20.0, 30.0, 40.0)
        self.assertEqual(intersection_over_union(box, box), 1.0)

    def test_disjoint_boxes_have_zero_iou(self) -> None:
        left = BoundingBox(0.0, 0.0, 10.0, 10.0)
        right = BoundingBox(20.0, 20.0, 30.0, 30.0)
        self.assertEqual(intersection_over_union(left, right), 0.0)


class AssociationTests(unittest.TestCase):
    def test_best_one_to_one_matches_are_selected(self) -> None:
        tracks = (
            track("track-a", BoundingBox(10.0, 10.0, 50.0, 50.0)),
            track("track-b", BoundingBox(200.0, 100.0, 250.0, 150.0)),
        )
        detections = (
            detection("det-b", BoundingBox(202.0, 102.0, 252.0, 152.0)),
            detection("det-a", BoundingBox(12.0, 12.0, 52.0, 52.0)),
        )

        result = associate(tracks, detections, minimum_iou=0.3)

        self.assertEqual(
            tuple((item.track_id, item.detection_id) for item in result.matches),
            (("track-a", "det-a"), ("track-b", "det-b")),
        )
        self.assertEqual(result.unmatched_track_ids, ())
        self.assertEqual(result.unmatched_detection_ids, ())

    def test_result_is_independent_of_input_order(self) -> None:
        tracks = (
            track("track-b", BoundingBox(20.0, 20.0, 60.0, 60.0)),
            track("track-a", BoundingBox(20.0, 20.0, 60.0, 60.0)),
        )
        detections = (
            detection("det-b", BoundingBox(20.0, 20.0, 60.0, 60.0)),
            detection("det-a", BoundingBox(20.0, 20.0, 60.0, 60.0)),
        )

        forward = associate(tracks, detections, minimum_iou=0.5)
        reverse = associate(
            tuple(reversed(tracks)),
            tuple(reversed(detections)),
            minimum_iou=0.5,
        )

        self.assertEqual(forward, reverse)
        self.assertEqual(
            tuple((item.track_id, item.detection_id) for item in forward.matches),
            (("track-a", "det-a"), ("track-b", "det-b")),
        )

    def test_class_mismatch_remains_unmatched(self) -> None:
        result = associate(
            (track("track-a", BoundingBox(5.0, 5.0, 25.0, 25.0)),),
            (
                detection(
                    "det-a",
                    BoundingBox(5.0, 5.0, 25.0, 25.0),
                    class_label="vehicle",
                ),
            ),
            minimum_iou=0.1,
        )

        self.assertEqual(result.matches, ())
        self.assertEqual(result.unmatched_track_ids, ("track-a",))
        self.assertEqual(result.unmatched_detection_ids, ("det-a",))

    def test_one_detection_cannot_match_two_tracks(self) -> None:
        result = associate(
            (
                track("track-a", BoundingBox(10.0, 10.0, 40.0, 40.0)),
                track("track-b", BoundingBox(10.0, 10.0, 40.0, 40.0)),
            ),
            (detection("det-a", BoundingBox(10.0, 10.0, 40.0, 40.0)),),
            minimum_iou=0.5,
        )

        self.assertEqual(len(result.matches), 1)
        self.assertEqual(result.matches[0].track_id, "track-a")
        self.assertEqual(result.unmatched_track_ids, ("track-b",))

    def test_duplicate_detection_ids_are_rejected(self) -> None:
        item = detection("det-a", BoundingBox(10.0, 10.0, 40.0, 40.0))
        with self.assertRaises(ValueError):
            associate((), (item, item), minimum_iou=0.5)

    def test_inactive_tracks_are_rejected(self) -> None:
        inactive = track(
            "track-a",
            BoundingBox(10.0, 10.0, 40.0, 40.0),
            state=TrackState.LOST,
        )
        with self.assertRaises(ValueError):
            associate((inactive,), (), minimum_iou=0.5)


if __name__ == "__main__":
    unittest.main()
