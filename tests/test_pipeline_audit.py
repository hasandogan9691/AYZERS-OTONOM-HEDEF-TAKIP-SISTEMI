import math
import unittest

from ayzers_target_tracking.audit import (
    AuditAction,
    AuditCapacityError,
    AuditLedger,
)
from ayzers_target_tracking.contracts import (
    BoundingBox,
    DetectionEvidence,
    FrameSource,
)
from ayzers_target_tracking.ingestion import (
    BoundedFrameQueue,
    FrameEnvelope,
    IngestionConfig,
    IngestionStatus,
)
from ayzers_target_tracking.lifecycle import TrackingEngine
from ayzers_target_tracking.pipeline import (
    ProcessingStatus,
    TrackingPipeline,
)


MODEL_SHA = "e" * 64


def frame(
    frame_id: str = "frame-1",
    captured: float = 1.0,
    received: float = 1.1,
) -> FrameEnvelope:
    return FrameEnvelope(
        source=FrameSource(
            sensor_id="camera-front",
            frame_id=frame_id,
            captured_monotonic_s=captured,
            width_px=640,
            height_px=480,
        ),
        payload_ref=f"memory://{frame_id}",
        received_monotonic_s=received,
    )


class ValidDetector:
    detector_id = "valid-detector"

    def detect(self, observed_frame):
        return (
            DetectionEvidence(
                detection_id="det-" + observed_frame.source.frame_id,
                source=observed_frame.source,
                class_label="aircraft",
                confidence=0.9,
                bbox=BoundingBox(10.0, 10.0, 50.0, 50.0),
                model_id="synthetic-model",
                model_sha256=MODEL_SHA,
            ),
        )


class InvalidDetector:
    detector_id = "invalid-detector"

    def detect(self, observed_frame):
        return []


def pipeline(detector=None) -> TrackingPipeline:
    return TrackingPipeline(
        queue=BoundedFrameQueue(
            IngestionConfig(capacity=2, maximum_age_s=0.5)
        ),
        detector=detector or ValidDetector(),
        engine=TrackingEngine(),
    )


class PipelineTests(unittest.TestCase):
    def test_accepted_frame_is_processed_and_audited(self) -> None:
        system = pipeline()
        accepted = system.submit(frame())
        result = system.process_next()

        self.assertEqual(accepted.status, IngestionStatus.ACCEPTED)
        self.assertEqual(result.status, ProcessingStatus.PROCESSED)
        self.assertEqual(len(result.detections), 1)
        self.assertEqual(len(result.tracks), 1)

        records = system.audit.records()
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0].action, AuditAction.INGESTION)
        self.assertEqual(records[1].action, AuditAction.PROCESSING)
        self.assertEqual(records[1].previous_hash, records[0].record_hash)
        self.assertTrue(system.audit.verify())

    def test_rejected_ingestion_is_still_audited(self) -> None:
        system = pipeline()
        decision = system.submit(
            frame(captured=1.0, received=2.0)
        )

        self.assertEqual(
            decision.status,
            IngestionStatus.REJECTED_STALE,
        )
        records = system.audit.records()
        self.assertEqual(len(records), 1)
        self.assertEqual(
            records[0].outcome,
            IngestionStatus.REJECTED_STALE.value,
        )
        self.assertTrue(system.audit.verify())

    def test_invalid_detector_output_fails_closed(self) -> None:
        system = pipeline(InvalidDetector())
        system.submit(frame())

        result = system.process_next()

        self.assertEqual(result.status, ProcessingStatus.REJECTED)
        self.assertEqual(result.detections, ())
        self.assertEqual(result.tracks, ())
        self.assertEqual(result.audit_record.error_code, "ValueError")
        self.assertTrue(system.audit.verify())

    def test_empty_queue_returns_no_frame_without_fake_audit(self) -> None:
        system = pipeline()
        result = system.process_next()
        self.assertEqual(result.status, ProcessingStatus.NO_FRAME)
        self.assertIsNone(result.audit_record)
        self.assertEqual(system.audit.records(), ())


    def test_full_audit_ledger_preserves_queued_frame(self) -> None:
        queue = BoundedFrameQueue()
        engine = TrackingEngine()
        audit = AuditLedger(max_records=1)
        system = TrackingPipeline(
            queue=queue,
            detector=ValidDetector(),
            engine=engine,
            audit=audit,
        )
        system.submit(frame())

        with self.assertRaises(AuditCapacityError):
            system.process_next()

        self.assertEqual(len(queue), 1)
        self.assertEqual(engine.snapshots(), ())
        self.assertEqual(len(audit), 1)
        self.assertTrue(audit.verify())


class AuditTests(unittest.TestCase):
    def test_equal_inputs_create_equal_hash_chain(self) -> None:
        first = AuditLedger()
        second = AuditLedger()

        for ledger in (first, second):
            ledger.append(
                action=AuditAction.INGESTION,
                outcome="ACCEPTED",
                sensor_id="camera-front",
                frame_id="frame-1",
                captured_monotonic_s=1.0,
            )
            ledger.append(
                action=AuditAction.PROCESSING,
                outcome="PROCESSED",
                sensor_id="camera-front",
                frame_id="frame-1",
                captured_monotonic_s=1.0,
                detection_count=1,
                track_count=1,
            )

        self.assertEqual(first.records(), second.records())
        self.assertTrue(first.verify())
        self.assertTrue(second.verify())

    def test_chain_begins_with_explicit_genesis_hash(self) -> None:
        ledger = AuditLedger()
        record = ledger.append(
            action=AuditAction.INGESTION,
            outcome="ACCEPTED",
            sensor_id="camera-front",
            frame_id="frame-1",
            captured_monotonic_s=1.0,
        )
        self.assertEqual(record.sequence, 1)
        self.assertEqual(record.previous_hash, "0" * 64)
        self.assertTrue(ledger.verify())


    def test_capacity_and_timestamp_inputs_are_fail_closed(self) -> None:
        with self.assertRaises(ValueError):
            AuditLedger(max_records=0)

        ledger = AuditLedger(max_records=1)
        with self.assertRaises(ValueError):
            ledger.append(
                action=AuditAction.INGESTION,
                outcome="ACCEPTED",
                sensor_id="camera-front",
                frame_id="frame-1",
                captured_monotonic_s=math.nan,
            )
        self.assertEqual(len(ledger), 0)

        ledger.append(
            action=AuditAction.INGESTION,
            outcome="ACCEPTED",
            sensor_id="camera-front",
            frame_id="frame-1",
            captured_monotonic_s=1.0,
        )
        with self.assertRaises(AuditCapacityError):
            ledger.append(
                action=AuditAction.PROCESSING,
                outcome="PROCESSED",
                sensor_id="camera-front",
                frame_id="frame-1",
                captured_monotonic_s=1.0,
            )
        self.assertEqual(len(ledger), 1)
        self.assertTrue(ledger.verify())


if __name__ == "__main__":
    unittest.main()
