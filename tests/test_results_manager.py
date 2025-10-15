import os
import sys
import unittest
from datetime import datetime, timedelta

# Ensure the application modules are importable when running tests from project root.
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from results_manager import MonitoringResultsManager


class MonitoringResultsManagerTests(unittest.TestCase):
    def test_history_limit_prunes_oldest_run(self):
        manager = MonitoringResultsManager(history_limit=2, prune_on_access=True)
        url = "http://example.com"
        base_time = datetime.utcnow()

        for idx in range(3):
            summary = {"url": url, "timestamp": f"ts-{idx}", "uptime": 100.0}
            checks = [{"timestamp": f"check-{idx}", "success": True}]
            manager.store_run(url, summary, checks, completed_at=base_time + timedelta(seconds=idx))

        summary = manager.get_latest_summary(url)
        self.assertEqual(summary["timestamp"], "ts-2")
        self.assertEqual(summary["retention_size"], 2)

        detailed = manager.get_latest_checks(url)
        self.assertEqual(len(detailed["checks"]), 1)
        self.assertEqual(detailed["checks"][0]["timestamp"], "check-2")
        self.assertEqual(detailed["retention_size"], 2)

    def test_ttl_prunes_expired_runs_on_access(self):
        manager = MonitoringResultsManager(history_limit=5, ttl_seconds=None, prune_on_access=True)
        url = "http://example.org"
        now = datetime.utcnow()

        old_summary = {"url": url, "timestamp": "old-ts", "uptime": 80.0}
        manager.store_run(
            url,
            old_summary,
            [{"timestamp": "old-check", "success": False}],
            completed_at=now - timedelta(seconds=5),
        )

        new_summary = {"url": url, "timestamp": "new-ts", "uptime": 90.0}
        manager.store_run(
            url,
            new_summary,
            [{"timestamp": "new-check", "success": True}],
            completed_at=now,
        )

        pre_prune_summary = manager.get_latest_summary(url)
        self.assertEqual(pre_prune_summary["retention_size"], 2)

        manager.ttl_seconds = 2

        summary = manager.get_latest_summary(url)
        self.assertEqual(summary["timestamp"], "new-ts")
        self.assertEqual(summary["retention_size"], 1)

        detailed = manager.get_latest_checks(url)
        self.assertEqual(detailed["retention_size"], 1)
        self.assertEqual(detailed["last_run_timestamp"], "new-ts")
        self.assertEqual(len(detailed["checks"]), 1)
        self.assertEqual(detailed["checks"][0]["timestamp"], "new-check")

        summaries = manager.get_all_summaries()
        self.assertIn(url, summaries)
        self.assertEqual(summaries[url]["retention_size"], 1)


if __name__ == "__main__":
    unittest.main()
