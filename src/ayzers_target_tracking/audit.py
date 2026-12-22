"""Deterministic append-only audit records for the tracking pipeline."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from enum import StrEnum


class AuditAction(StrEnum):
    INGESTION = "INGESTION"
    PROCESSING = "PROCESSING"


@dataclass(frozen=True, slots=True)
class AuditRecord:
    sequence: int
    action: AuditAction
    outcome: str
    sensor_id: str
    frame_id: str
    captured_monotonic_s: float
    detection_count: int
    track_count: int
    error_code: str | None
    previous_hash: str
    record_hash: str


class AuditLedger:
    """In-memory append-only ledger with deterministic SHA-256 chaining."""

    GENESIS_HASH = "0" * 64

    def __init__(self) -> None:
        self._records: list[AuditRecord] = []

    def records(self) -> tuple[AuditRecord, ...]:
        return tuple(self._records)

    def append(
        self,
        *,
        action: AuditAction,
        outcome: str,
        sensor_id: str,
        frame_id: str,
        captured_monotonic_s: float,
        detection_count: int = 0,
        track_count: int = 0,
        error_code: str | None = None,
    ) -> AuditRecord:
        if not isinstance(action, AuditAction):
            raise ValueError("action must be an AuditAction")
        for name, value in (
            ("outcome", outcome),
            ("sensor_id", sensor_id),
            ("frame_id", frame_id),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} cannot be empty")
        for name, value in (
            ("detection_count", detection_count),
            ("track_count", track_count),
        ):
            if (
                isinstance(value, bool)
                or not isinstance(value, int)
                or value < 0
            ):
                raise ValueError(f"{name} must be a non-negative integer")
        if error_code is not None and (
            not isinstance(error_code, str) or not error_code.strip()
        ):
            raise ValueError("error_code must be non-empty when present")

        previous_hash = (
            self._records[-1].record_hash
            if self._records
            else self.GENESIS_HASH
        )
        sequence = len(self._records) + 1
        payload = {
            "sequence": sequence,
            "action": action.value,
            "outcome": outcome,
            "sensor_id": sensor_id,
            "frame_id": frame_id,
            "captured_monotonic_s": captured_monotonic_s,
            "detection_count": detection_count,
            "track_count": track_count,
            "error_code": error_code,
            "previous_hash": previous_hash,
        }
        encoded = json.dumps(
            payload,
            ensure_ascii=True,
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        record_hash = hashlib.sha256(encoded).hexdigest()
        record = AuditRecord(
            sequence=sequence,
            action=action,
            outcome=outcome,
            sensor_id=sensor_id,
            frame_id=frame_id,
            captured_monotonic_s=captured_monotonic_s,
            detection_count=detection_count,
            track_count=track_count,
            error_code=error_code,
            previous_hash=previous_hash,
            record_hash=record_hash,
        )
        self._records.append(record)
        return record

    def verify(self) -> bool:
        previous_hash = self.GENESIS_HASH
        for expected_sequence, record in enumerate(self._records, start=1):
            if record.sequence != expected_sequence:
                return False
            if record.previous_hash != previous_hash:
                return False
            payload = asdict(record)
            payload["action"] = record.action.value
            claimed_hash = payload.pop("record_hash")
            encoded = json.dumps(
                payload,
                ensure_ascii=True,
                allow_nan=False,
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
            if hashlib.sha256(encoded).hexdigest() != claimed_hash:
                return False
            previous_hash = record.record_hash
        return True
