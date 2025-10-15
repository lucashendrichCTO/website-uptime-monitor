from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta
import threading
from typing import Deque, Dict, List, Optional


@dataclass
class MonitorRun:
    """Container for a single monitoring run."""

    summary: Dict[str, object]
    checks: List[Dict[str, object]]
    completed_at: datetime

    @property
    def completed_at_iso(self) -> str:
        return self.completed_at.isoformat(timespec="seconds") + "Z"


class MonitoringResultsManager:
    """Manage monitoring results with bounded per-URL retention."""

    def __init__(
        self,
        history_limit: int = 100,
        ttl_seconds: Optional[int] = None,
        prune_on_access: bool = True,
    ) -> None:
        if history_limit <= 0:
            raise ValueError("history_limit must be a positive integer")

        self.history_limit = history_limit
        self.ttl_seconds = ttl_seconds
        self.prune_on_access = prune_on_access
        self._histories: Dict[str, Deque[MonitorRun]] = {}
        self._lock = threading.Lock()

    def store_run(
        self,
        url: str,
        summary: Dict[str, object],
        checks: List[Dict[str, object]],
        *,
        completed_at: Optional[datetime] = None,
    ) -> None:
        """Persist a monitoring run for the given URL."""
        if completed_at is None:
            completed_at = datetime.utcnow()

        run = MonitorRun(summary=dict(summary), checks=list(checks), completed_at=completed_at)

        with self._lock:
            history = self._histories.setdefault(url, deque(maxlen=self.history_limit))
            history.append(run)
            # deque with maxlen automatically discards the oldest entry
            self._prune_locked(url, history)

    def get_latest_summary(self, url: str) -> Dict[str, object]:
        """Return the most recent summary for the URL with retention metadata."""
        with self._lock:
            history = self._histories.get(url)
            if history is None:
                return {}

            self._conditional_prune_locked(url, history)
            if not history:
                self._histories.pop(url, None)
                return {}

            latest = history[-1]
            summary = dict(latest.summary)
            summary.setdefault("timestamp", latest.completed_at_iso)
            summary["last_run_timestamp"] = summary["timestamp"]
            summary["retention_size"] = len(history)
            return summary

    def get_all_summaries(self) -> Dict[str, Dict[str, object]]:
        """Return the latest summary for every tracked URL."""
        with self._lock:
            urls = list(self._histories.keys())

        summaries: Dict[str, Dict[str, object]] = {}
        for url in urls:
            summary = self.get_latest_summary(url)
            if summary:
                summaries[url] = summary
        return summaries

    def get_latest_checks(self, url: str) -> Dict[str, object]:
        """Return the detailed check results for the most recent run."""
        with self._lock:
            history = self._histories.get(url)
            if history is None:
                return {"url": url, "checks": [], "last_run_timestamp": None, "retention_size": 0}

            self._conditional_prune_locked(url, history)
            if not history:
                self._histories.pop(url, None)
                return {"url": url, "checks": [], "last_run_timestamp": None, "retention_size": 0}

            latest = history[-1]
            return {
                "url": url,
                "checks": list(latest.checks),
                "last_run_timestamp": latest.summary.get("timestamp", latest.completed_at_iso),
                "retention_size": len(history),
            }

    def get_all_checks(self) -> Dict[str, Dict[str, object]]:
        """Return summaries of detailed checks for every URL."""
        with self._lock:
            urls = list(self._histories.keys())

        checks: Dict[str, Dict[str, object]] = {}
        for url in urls:
            latest = self.get_latest_checks(url)
            if latest.get("retention_size", 0):
                checks[url] = latest
        return checks

    def prune(self, url: Optional[str] = None) -> None:
        """Prune stale entries. If URL omitted, prune all histories."""
        with self._lock:
            if url is not None:
                history = self._histories.get(url)
                if history is None:
                    return
                self._prune_locked(url, history)
                if not history:
                    self._histories.pop(url, None)
                return

            for key in list(self._histories.keys()):
                history = self._histories.get(key)
                if history is None:
                    continue
                self._prune_locked(key, history)
                if not history:
                    self._histories.pop(key, None)

    def _conditional_prune_locked(self, url: str, history: Deque[MonitorRun]) -> None:
        if self.prune_on_access:
            self._prune_locked(url, history)

    def _prune_locked(self, url: str, history: Deque[MonitorRun]) -> None:
        if self.ttl_seconds is None:
            return

        cutoff = datetime.utcnow() - timedelta(seconds=self.ttl_seconds)
        removed = False
        while history and history[0].completed_at < cutoff:
            history.popleft()
            removed = True

        if removed and not history:
            # The caller will clean up the empty entry if needed.
            self._histories[url] = history
