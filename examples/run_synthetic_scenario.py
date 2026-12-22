"""Run a four-frame offline scenario. No camera or flight system is used."""

from ayzers_target_tracking import (
    BoundedFrameQueue,
    BoundingBox,
    FrameEnvelope,
    FrameSource,
    IngestionConfig,
    LifecycleConfig,
    SyntheticDetector,
    SyntheticObject,
    TrackingEngine,
    TrackingPipeline,
)


def make_frame(index: int) -> FrameEnvelope:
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


scenes = {
    "synthetic://frame-1": (
        SyntheticObject(
            "aircraft-a",
            "aircraft",
            0.90,
            BoundingBox(100.0, 100.0, 180.0, 180.0),
        ),
    ),
    "synthetic://frame-2": (
        SyntheticObject(
            "aircraft-a",
            "aircraft",
            0.92,
            BoundingBox(105.0, 102.0, 185.0, 182.0),
        ),
    ),
    "synthetic://frame-3": (),
    "synthetic://frame-4": (),
}

pipeline = TrackingPipeline(
    queue=BoundedFrameQueue(
        IngestionConfig(capacity=1, maximum_age_s=0.5)
    ),
    detector=SyntheticDetector(scenes),
    engine=TrackingEngine(
        LifecycleConfig(
            minimum_iou=0.3,
            minimum_confirmations=2,
            stale_after_misses=2,
        )
    ),
)

for frame_index in range(1, 5):
    pipeline.submit(make_frame(frame_index))
    result = pipeline.process_next()
    states = ",".join(
        f"{track.track_id}:{track.state.value}"
        for track in result.tracks
    )
    print(
        f"frame={frame_index} status={result.status.value} "
        f"tracks={states or '-'}"
    )

print(
    f"audit_records={len(pipeline.audit.records())} "
    f"audit_verified={pipeline.audit.verify()}"
)
