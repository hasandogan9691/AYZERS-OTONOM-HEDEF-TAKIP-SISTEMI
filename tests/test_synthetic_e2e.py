import unittest

from ayzers_target_tracking import (
    BoundedFrameQueue,
    BoundingBox,
    FrameEnvelope,
    FrameSource,
    IngestionConfig,
    LifecycleConfig,
    ProcessingStatus,
    SyntheticDetector,
    SyntheticObject,
    TrackState,
    TrackingEngine,
    TrackingPipeline,
)


def frame(index: int) -> FrameEnvelope:
    timestamp = float(index)
    return FrameEnvelope(
        source=FrameSource(
            sensor_id="synthetic-camera",
            frame_id=f"frame-{index}",
            captured_monotonic_s=timestamp,
            width_px=640,
            height_px=480,
        ),
        payload_ref=f"synthetic://frame-{index}",
        received_monotonic_s=timestamp + 0.1,
    )


def scenes():
    return {
        "synthetic://frame-1": (
            SyntheticObject(
                object_id="aircraft-a",
                class_label="aircraft",
                confidence=0.90,
                bbox=BoundingBox(100.0, 100.0, 180.0, 180.0),
            ),
        ),
        "synthetic://frame-2": (
            SyntheticObject(
                object_id="aircraft-a",
                class_label="aircraft",
                confidence=0.92,
                bbox=BoundingBox(105.0, 102.0, 185.0, 182.0),
            ),
        ),
        "synthetic://frame-3": (),
        "synthetic://frame-4": (),
    }


def run_scenario():
    system = TrackingPipeline(
        queue=BoundedFrameQueue(
            IngestionConfig(capacity=1, maximum_age_s=0.5)
        ),
        detector=SyntheticDetector(scenes()),
        engine=TrackingEngine(
            LifecycleConfig(
                minimum_iou=0.3,
                minimum_confirmations=2,
                stale_after_misses=2,
            )
        ),
    )
    results = []
    for index in range(1, 5):
        system.submit(frame(index))
        results.append(system.process_next())
    return tuple(results), system.audit.records(), system.audit.verify()


class SyntheticEndToEndTests(unittest.TestCase):
    def test_complete_lifecycle_runs_through_pipeline(self) -> None:
        results, records, verified = run_scenario()

        self.assertEqual(
            tuple(result.status for result in results),
            (ProcessingStatus.PROCESSED,) * 4,
        )
        self.assertEqual(
            tuple(result.tracks[0].state for result in results),
            (
                TrackState.TENTATIVE,
                TrackState.CONFIRMED,
                TrackState.LOST,
                TrackState.STALE,
            ),
        )
        self.assertEqual(
            tuple(result.tracks[0].track_id for result in results),
            ("track-000001",) * 4,
        )
        self.assertEqual(len(records), 8)
        self.assertTrue(verified)

    def test_complete_scenario_is_deterministic(self) -> None:
        first_results, first_records, _ = run_scenario()
        second_results, second_records, _ = run_scenario()

        self.assertEqual(first_results, second_results)
        self.assertEqual(first_records, second_records)

    def test_unregistered_synthetic_frame_fails_closed(self) -> None:
        system = TrackingPipeline(
            queue=BoundedFrameQueue(),
            detector=SyntheticDetector({}),
            engine=TrackingEngine(),
        )
        system.submit(frame(1))

        result = system.process_next()

        self.assertEqual(result.status, ProcessingStatus.REJECTED)
        self.assertEqual(result.detections, ())
        self.assertEqual(result.tracks, ())
        self.assertEqual(result.audit_record.error_code, "ValueError")
        self.assertTrue(system.audit.verify())

    def test_synthetic_output_order_uses_object_id(self) -> None:
        observed = frame(1)
        detector = SyntheticDetector(
            {
                observed.payload_ref: (
                    SyntheticObject(
                        "z-object",
                        "aircraft",
                        0.8,
                        BoundingBox(200.0, 200.0, 250.0, 250.0),
                    ),
                    SyntheticObject(
                        "a-object",
                        "aircraft",
                        0.9,
                        BoundingBox(10.0, 10.0, 50.0, 50.0),
                    ),
                )
            }
        )

        detections = detector.detect(observed)

        self.assertEqual(
            tuple(item.detection_id for item in detections),
            ("frame-1:a-object", "frame-1:z-object"),
        )


if __name__ == "__main__":
    unittest.main()
