import unittest

from ayzers_target_tracking.contracts import (
    BoundingBox,
    DetectionEvidence,
    FrameSource,
)
from ayzers_target_tracking.detector import run_detector
from ayzers_target_tracking.ingestion import (
    BoundedFrameQueue,
    FrameEnvelope,
    IngestionConfig,
    IngestionStatus,
)


MODEL_SHA = "d" * 64


def envelope(
    frame_id: str,
    captured: float,
    received: float,
    sensor_id: str = "camera-front",
) -> FrameEnvelope:
    return FrameEnvelope(
        source=FrameSource(
            sensor_id=sensor_id,
            frame_id=frame_id,
            captured_monotonic_s=captured,
            width_px=640,
            height_px=480,
        ),
        payload_ref=f"memory://{sensor_id}/{frame_id}",
        received_monotonic_s=received,
    )


def evidence(
    detection_id: str,
    source: FrameSource,
) -> DetectionEvidence:
    return DetectionEvidence(
        detection_id=detection_id,
        source=source,
        class_label="aircraft",
        confidence=0.9,
        bbox=BoundingBox(10.0, 10.0, 50.0, 50.0),
        model_id="fake-model",
        model_sha256=MODEL_SHA,
    )


class FrameQueueTests(unittest.TestCase):
    def test_accepts_fresh_ordered_frame(self) -> None:
        queue = BoundedFrameQueue(IngestionConfig(capacity=2, maximum_age_s=0.5))
        item = envelope("frame-1", 1.0, 1.1)

        decision = queue.submit(item)

        self.assertEqual(decision.status, IngestionStatus.ACCEPTED)
        self.assertEqual(decision.queue_size, 1)
        self.assertEqual(queue.pop(), item)

    def test_stale_frame_is_rejected(self) -> None:
        queue = BoundedFrameQueue(IngestionConfig(maximum_age_s=0.5))
        decision = queue.submit(envelope("frame-1", 1.0, 1.6))
        self.assertEqual(decision.status, IngestionStatus.REJECTED_STALE)
        self.assertEqual(len(queue), 0)

    def test_out_of_order_frame_is_rejected(self) -> None:
        queue = BoundedFrameQueue()
        self.assertEqual(
            queue.submit(envelope("frame-2", 2.0, 2.1)).status,
            IngestionStatus.ACCEPTED,
        )
        decision = queue.submit(envelope("frame-1", 1.0, 2.1))
        self.assertEqual(
            decision.status,
            IngestionStatus.REJECTED_OUT_OF_ORDER,
        )

    def test_duplicate_remains_rejected_after_pop(self) -> None:
        queue = BoundedFrameQueue()
        item = envelope("frame-1", 1.0, 1.1)
        queue.submit(item)
        queue.pop()

        decision = queue.submit(item)

        self.assertEqual(
            decision.status,
            IngestionStatus.REJECTED_DUPLICATE,
        )

    def test_full_queue_rejects_new_without_dropping_old(self) -> None:
        queue = BoundedFrameQueue(IngestionConfig(capacity=1))
        first = envelope("frame-1", 1.0, 1.1)
        second = envelope("frame-2", 2.0, 2.1)
        queue.submit(first)

        decision = queue.submit(second)

        self.assertEqual(decision.status, IngestionStatus.REJECTED_FULL)
        self.assertEqual(queue.pop(), first)
        self.assertIsNone(queue.pop())

    def test_sensor_order_is_independent(self) -> None:
        queue = BoundedFrameQueue(IngestionConfig(capacity=2))
        first = queue.submit(envelope("frame-1", 2.0, 2.1, "camera-a"))
        second = queue.submit(envelope("frame-1", 1.0, 1.1, "camera-b"))
        self.assertEqual(first.status, IngestionStatus.ACCEPTED)
        self.assertEqual(second.status, IngestionStatus.ACCEPTED)


    def test_replay_history_is_bounded(self) -> None:
        queue = BoundedFrameQueue(
            IngestionConfig(
                capacity=1,
                maximum_age_s=0.5,
                replay_window_size=1,
            )
        )
        queue.submit(envelope("frame-1", 1.0, 1.1))
        queue.pop()
        queue.submit(envelope("frame-2", 2.0, 2.1))
        queue.pop()

        self.assertEqual(queue.replay_history_size, 1)
        replay = queue.submit(envelope("frame-1", 1.0, 2.1))
        self.assertEqual(
            replay.status,
            IngestionStatus.REJECTED_OUT_OF_ORDER,
        )

    def test_invalid_replay_window_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            IngestionConfig(replay_window_size=0)


class FakeDetector:
    detector_id = "fake-detector"

    def __init__(self, output):
        self._output = output

    def detect(self, frame):
        return self._output


class DetectorBoundaryTests(unittest.TestCase):
    def test_valid_detector_output_is_accepted(self) -> None:
        frame = envelope("frame-1", 1.0, 1.1)
        output = (evidence("det-1", frame.source),)
        self.assertEqual(run_detector(FakeDetector(output), frame), output)

    def test_cross_frame_output_is_rejected(self) -> None:
        frame = envelope("frame-1", 1.0, 1.1)
        other = envelope("frame-2", 2.0, 2.1)
        output = (evidence("det-1", other.source),)
        with self.assertRaises(ValueError):
            run_detector(FakeDetector(output), frame)

    def test_mutable_detector_output_is_rejected(self) -> None:
        frame = envelope("frame-1", 1.0, 1.1)
        output = [evidence("det-1", frame.source)]
        with self.assertRaises(ValueError):
            run_detector(FakeDetector(output), frame)

    def test_duplicate_detection_ids_are_rejected(self) -> None:
        frame = envelope("frame-1", 1.0, 1.1)
        item = evidence("det-1", frame.source)
        with self.assertRaises(ValueError):
            run_detector(FakeDetector((item, item)), frame)


if __name__ == "__main__":
    unittest.main()
