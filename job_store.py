from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from .models import JobRecord, JobStatus


class JobStore:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def _read_all(self) -> dict[str, dict]:
        if not self.path.exists():
            return {}
        with self.path.open("r", encoding="utf-8") as f:
            return json.load(f)

    def _write_all(self, data: dict[str, dict]) -> None:
        tmp = self.path.with_suffix(".tmp")
        with tmp.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2, default=str)
        tmp.replace(self.path)

    def save(self, record: JobRecord) -> None:
        with self._lock:
            data = self._read_all()
            record.updated_at = datetime.now(timezone.utc)
            data[record.job_id] = record.model_dump(mode="json")
            self._write_all(data)

    def get(self, job_id: str) -> Optional[JobRecord]:
        with self._lock:
            data = self._read_all()
        raw = data.get(job_id)
        return JobRecord.model_validate(raw) if raw else None

    def update_status(
        self,
        record: JobRecord,
        status: JobStatus,
        *,
        error: Optional[str] = None,
        log: Optional[str] = None,
    ) -> JobRecord:
        record.status = status
        if error:
            record.error = error
        if log:
            record.logs.append(log)
        self.save(record)
        return record
