import unittest

from ayzers_target_tracking import (
    BoundingBox,
    DetectionEvidence,
    FrameSource,
    LifecycleConfig,
    ReplayFrame,
    TrackState,
    TrackingEngine,
    run_replay,
)


MODEL_SHA = "c" * 64
BOX = BoundingBox(100.0, 100.0, 180.0, 180.0)


def detection(
    detection_id: str,
    timestamp: float,
    bbox: BoundingBox = BOX,
) -> DetectionEvidence:
    return DetectionEvidence(
        detection_id=detection_id,
        source=FrameSource(
            sensor_id="synthetic-camera",
            frame_id=f"frame-{timestamp}",
            captured_monotonic_s=timestamp,
            width_px=640,
            height_px=480,
        ),
        class_label="aircraft",
        confidence=0.9,
        bbox=bbox,
        model_id="synthetic-v1",
        model_sha256=MODEL_SHA,
    )


class LifecycleTests(unittest.TestCase):
    def test_tentative_confirmed_lost_stale_transition(self) -> None:
        engine = TrackingEngine(
            LifecycleConfig(
                minimum_iou=0.3,
                minimum_confirmations=2,
                stale_after_misses=2,
            )
        )

        first = engine.step(1.0, (detection("det-1", 1.0),))
        self.assertEqual(first[0].state, TrackState.TENTATIVE)
        self.assertEqual(first[0].track_id, "track-000001")

        second = engine.step(2.0, (detection("det-2", 2.0),))
        self.assertEqual(second[0].state, TrackState.CONFIRMED)
        self.assertEqual(second[0].track_id, "track-000001")

        third = engine.step(3.0, ())
        self.assertEqual(third[0].state, TrackState.LOST)
        self.assertFalse(third[0].active)

        fourth = engine.step(4.0, ())
        self.assertEqual(fourth[0].state, TrackState.STALE)
        self.assertFalse(fourth[0].active)

    def test_non_overlapping_detection_opens_new_track(self) -> None:
        engine = TrackingEngine()
        first = engine.step(1.0, (detection("det-1", 1.0),))
        second = engine.step(
            2.0,
            (
                detection(
                    "det-2",
                    2.0,
                    BoundingBox(300.0, 300.0, 380.0, 380.0),
                ),
            ),
        )

        self.assertEqual(first[0].track_id, "track-000001")
        self.assertEqual(
            tuple(snapshot.track_id for snapshot in second),
            ("track-000001", "track-000002"),
        )
        self.assertEqual(second[0].state, TrackState.LOST)
        self.assertEqual(second[1].state, TrackState.TENTATIVE)

    def test_cycle_time_must_increase(self) -> None:
        engine = TrackingEngine()
        engine.step(1.0, ())
        with self.assertRaises(ValueError):
            engine.step(1.0, ())

    def test_detection_timestamp_must_match_cycle(self) -> None:
        engine = TrackingEngine()
        with self.assertRaises(ValueError):
            engine.step(2.0, (detection("det-1", 1.0),))

    def test_invalid_lifecycle_configuration_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            LifecycleConfig(minimum_confirmations=0)
        with self.assertRaises(ValueError):
            LifecycleConfig(stale_after_misses=0)
        with self.assertRaises(ValueError):
            LifecycleConfig(stale_retention_cycles=0)


    def test_stale_track_is_pruned_after_bounded_retention(self) -> None:
        engine = TrackingEngine(
            LifecycleConfig(
                minimum_confirmations=1,
                stale_after_misses=2,
                stale_retention_cycles=2,
            )
        )
        engine.step(1.0, (detection("det-1", 1.0),))
        self.assertEqual(
            engine.step(2.0, ())[0].state,
            TrackState.LOST,
        )
        self.assertEqual(
            engine.step(3.0, ())[0].state,
            TrackState.STALE,
        )
        self.assertEqual(
            engine.step(4.0, ())[0].state,
            TrackState.STALE,
        )
        self.assertEqual(engine.step(5.0, ()), ())


class ReplayTests(unittest.TestCase):
    def test_same_replay_produces_identical_result(self) -> None:
        frames = (
            ReplayFrame(1.0, (detection("det-1", 1.0),)),
            ReplayFrame(2.0, (detection("det-2", 2.0),)),
            ReplayFrame(3.0, ()),
            ReplayFrame(4.0, ()),
        )
        config = LifecycleConfig(
            minimum_iou=0.3,
            minimum_confirmations=2,
            stale_after_misses=2,
        )

        first = run_replay(frames, config=config)
        second = run_replay(frames, config=config)

        self.assertEqual(first, second)
        self.assertEqual(
            tuple(cycle.snapshots[0].state for cycle in first.cycles),
            (
                TrackState.TENTATIVE,
                TrackState.CONFIRMED,
                TrackState.LOST,
                TrackState.STALE,
            ),
        )

    def test_replay_uses_fresh_engine_each_time(self) -> None:
        frames = (ReplayFrame(1.0, (detection("det-1", 1.0),)),)

        first = run_replay(frames)
        second = run_replay(frames)

        self.assertEqual(
            first.cycles[0].snapshots[0].track_id,
            "track-000001",
        )
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
