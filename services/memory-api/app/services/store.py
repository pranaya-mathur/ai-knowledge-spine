from __future__ import annotations

from datetime import UTC, datetime


class ExplainStore:
    def __init__(self) -> None:
        self._entries: dict[str, dict] = {}

    def save(self, query_id: str, payload: dict) -> None:
        self._entries[query_id] = {**payload, "timestamp": datetime.now(UTC)}

    def get(self, query_id: str) -> dict | None:
        return self._entries.get(query_id)


explain_store = ExplainStore()
