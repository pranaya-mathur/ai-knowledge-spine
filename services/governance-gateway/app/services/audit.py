from __future__ import annotations

import json
from collections import Counter, deque
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock
from uuid import uuid4


class AuditStore:
    def __init__(self, log_path: str = "") -> None:
        self._lock = Lock()
        self._records: deque[dict] = deque(maxlen=10_000)
        self._log_path = Path(log_path) if log_path else None
        self._log_handle = None
        if self._log_path:
            self._log_path.parent.mkdir(parents=True, exist_ok=True)
            self._log_handle = self._log_path.open("a", encoding="utf-8")

    def append(self, payload: dict) -> str:
        audit_id = payload.get("audit_id") or str(uuid4())
        record = {**payload, "audit_id": audit_id, "timestamp": datetime.now(UTC).isoformat()}
        with self._lock:
            self._records.append(record)
            if self._log_handle:
                self._log_handle.write(json.dumps(record) + "\n")
                self._log_handle.flush()
        return audit_id

    def get(self, audit_id: str) -> dict | None:
        with self._lock:
            for record in reversed(self._records):
                if record["audit_id"] == audit_id:
                    return record
        if self._log_path and self._log_path.exists():
            for line in self._log_path.read_text(encoding="utf-8").splitlines():
                record = json.loads(line)
                if record.get("audit_id") == audit_id:
                    return record
        return None

    def metrics(self) -> dict:
        with self._lock:
            records = list(self._records)
        if not records:
            return {
                "total_requests": 0,
                "allow_count": 0,
                "deny_count": 0,
                "sme_route_count": 0,
                "block_count": 0,
                "avg_retrieval_confidence": 0.0,
                "citation_validation_pass_rate": 0.0,
            }
        decisions = Counter(record.get("decision") for record in records)
        confidences = [float(record.get("retrieval_confidence") or 0.0) for record in records]
        citation_rates = [1.0 if record.get("citation_validation_passed") else 0.0 for record in records]
        return {
            "total_requests": len(records),
            "allow_count": decisions.get("allow", 0),
            "deny_count": decisions.get("deny_no_sources", 0) + decisions.get("deny_policy", 0),
            "sme_route_count": decisions.get("route_sme_review", 0),
            "block_count": decisions.get("block_citation", 0) + decisions.get("block_retrieval", 0),
            "avg_retrieval_confidence": round(sum(confidences) / len(confidences), 4),
            "citation_validation_pass_rate": round(sum(citation_rates) / len(citation_rates), 4),
        }
