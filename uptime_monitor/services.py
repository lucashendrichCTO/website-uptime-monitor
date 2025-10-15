from __future__ import annotations

import threading
import time
from datetime import datetime

import requests

from .storage import ResultStore


class MonitoringService:
    """Coordinate website monitoring threads and persist their results."""

    def __init__(self, store: ResultStore, request_timeout: float) -> None:
        self.store = store
        self.request_timeout = request_timeout

    def start_monitoring(self, url: str, duration_minutes: int, frequency_ms: int) -> threading.Thread:
        thread = threading.Thread(
            target=self._monitor_website,
            args=(url, duration_minutes, frequency_ms),
            daemon=True,
        )
        thread.start()
        return thread

    def _monitor_website(self, url: str, duration_minutes: int, frequency_ms: int) -> None:
        start_time = time.time()
        end_time = start_time + (duration_minutes * 60)
        successful_checks = 0
        total_checks = 0
        check_results: list[dict] = []

        sleep_interval = max(frequency_ms / 1000, 0)

        while time.time() < end_time:
            check_time = time.time()
            is_success = self._perform_check(url)

            if is_success:
                successful_checks += 1
            total_checks += 1

            check_results.append(
                {
                    "timestamp": datetime.fromtimestamp(check_time).strftime("%H:%M:%S"),
                    "success": is_success,
                }
            )

            if sleep_interval:
                time.sleep(sleep_interval)

        uptime_percentage = (successful_checks / total_checks) * 100 if total_checks else 0.0
        summary = {
            "url": url,
            "uptime": uptime_percentage,
            "total_checks": total_checks,
            "successful_checks": successful_checks,
            "duration": duration_minutes,
            "frequency": frequency_ms,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

        self.store.save_result(url, summary, check_results)

    def _perform_check(self, url: str) -> bool:
        try:
            response = requests.get(url, timeout=self.request_timeout)
            return response.status_code == 200
        except requests.RequestException:
            return False
