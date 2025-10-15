from __future__ import annotations

from typing import Dict, Iterable, List, Optional


class ResultStore:
    """In-memory storage for monitoring summary and detailed results."""

    def __init__(self, retention_limit: Optional[int] = None) -> None:
        if retention_limit is not None and retention_limit <= 0:
            retention_limit = None
        self.retention_limit = retention_limit
        self._summaries: Dict[str, dict] = {}
        self._details: Dict[str, List[dict]] = {}

    def save_result(self, url: str, summary: dict, details: Iterable[dict]) -> None:
        details_list = list(details)
        if self.retention_limit is not None and len(details_list) > self.retention_limit:
            details_list = details_list[-self.retention_limit :]

        self._summaries[url] = dict(summary)
        self._details[url] = [dict(item) for item in details_list]

    def get_summary(self, url: Optional[str] = None):
        if url is None:
            return {key: dict(value) for key, value in self._summaries.items()}
        summary = self._summaries.get(url)
        return dict(summary) if summary else {}

    def get_details(self, url: Optional[str] = None):
        if url is None:
            return {key: [dict(item) for item in value] for key, value in self._details.items()}
        details = self._details.get(url)
        return [dict(item) for item in details] if details else []
