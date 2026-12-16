"""Offline tests for durable deferred inference task metadata."""
import hashlib
import tempfile
from datetime import datetime, timedelta, timezone
import unittest
from pathlib import Path

from affiliate_automation.llm.task_queue import DeferredTaskQueue
from affiliate_automation.studio.store import Store


class DeferredTaskQueueTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = Store(Path(self.tmp.name) / "studio.sqlite3")
        self.addCleanup(self.store.close)
        self.queue = DeferredTaskQueue(self.store)
        self.payload_hash = hashlib.sha256(b"private prompt").hexdigest()

    def test_deferred_task_is_durable_and_never_stores_prompt(self):
        task = self.queue.defer(
            task_id="task-001", purpose="market_analysis",
            payload_hash=self.payload_hash,
            reason="no_verified_free_capacity",
            requested_model="vendor/model:free",
        )
        self.assertEqual(task["status"], "DEFERRED")
        self.assertEqual(task["payload_hash"], self.payload_hash)
        stored = repr(self.store.get("llm_deferred_task", "task-001"))
        self.assertNotIn("private prompt", stored)
        self.assertNotIn("messages", stored)

        restarted = DeferredTaskQueue(Store(self.store.path))
        self.addCleanup(restarted.store.close)
        self.assertEqual(restarted.get("task-001")["status"], "DEFERRED")

    def test_task_transitions_are_versioned_and_non_replayable(self):
        self.queue.defer(
            task_id="task-002", purpose="content_generation",
            payload_hash=self.payload_hash, reason="quota_usage_unknown",
        )
        running = self.queue.start("task-002", self.payload_hash)
        self.assertEqual(running["status"], "RUNNING")
        self.assertEqual(running["attempt_count"], 1)
        completed = self.queue.complete("task-002", self.payload_hash)
        self.assertEqual(completed["status"], "COMPLETED")
        with self.assertRaisesRegex(ValueError, "not_ready"):
            self.queue.start("task-002", self.payload_hash)

    def test_unknown_outcome_cannot_be_requeued(self):
        self.queue.defer(
            task_id="task-003", purpose="market_analysis",
            payload_hash=self.payload_hash, reason="no_verified_free_capacity",
        )
        self.queue.start("task-003", self.payload_hash)
        unknown = self.queue.mark_unknown("task-003", self.payload_hash)
        self.assertEqual(unknown["status"], "UNKNOWN")
        with self.assertRaisesRegex(ValueError, "not_replayable"):
            self.queue.defer(
                task_id="task-003", purpose="market_analysis",
                payload_hash=self.payload_hash, reason="no_verified_free_capacity",
            )

    def test_defer_is_idempotent_but_payload_conflicts_are_rejected(self):
        first = self.queue.defer(
            task_id="task-004", purpose="market_analysis",
            payload_hash=self.payload_hash, reason="no_verified_free_capacity",
        )
        again = self.queue.defer(
            task_id="task-004", purpose="market_analysis",
            payload_hash=self.payload_hash, reason="quota_usage_unknown",
        )
        self.assertEqual(first["id"], again["id"])
        with self.assertRaisesRegex(ValueError, "conflict"):
            self.queue.defer(
                task_id="task-004", purpose="market_analysis",
                payload_hash="a" * 64, reason="no_verified_free_capacity",
            )

    def test_stale_running_task_recovers_as_unknown_and_never_replays(self):
        queue = DeferredTaskQueue(self.store, running_timeout_seconds=30)
        queue.defer(
            task_id="task-stale", purpose="market_analysis",
            payload_hash=self.payload_hash, reason="no_verified_free_capacity",
        )
        running = queue.start("task-stale", self.payload_hash)
        stale_started = (datetime.now(timezone.utc) - timedelta(seconds=31)).isoformat()
        body = {
            key: value for key, value in running.items()
            if key not in ("id", "version")
        }
        body.update(started_at=stale_started, updated_at=stale_started)
        self.store.put("llm_deferred_task", "task-stale", body, running["version"])

        recovered = queue.get("task-stale")
        self.assertEqual(recovered["status"], "UNKNOWN")
        self.assertEqual(recovered["reason"], "stale_running_recovered")
        with self.assertRaisesRegex(ValueError, "not_replayable"):
            queue.defer(
                task_id="task-stale", purpose="market_analysis",
                payload_hash=self.payload_hash, reason="no_verified_free_capacity",
            )

    def test_corrupt_persisted_task_is_not_treated_as_missing(self):
        stamp = datetime.now(timezone.utc).isoformat()
        self.store.db.execute(
            "INSERT INTO revisions(kind,id,version,body,at) VALUES(?,?,?,?,?)",
            ("llm_deferred_task", "task-corrupt", 1, "{invalid-json", stamp),
        )
        self.store.db.commit()
        with self.assertRaises(ValueError):
            self.queue.get("task-corrupt")
        # The corrupt record remains present; it is never silently replaced as a new task.
        row = self.store.db.execute(
            "SELECT COUNT(*) FROM revisions WHERE kind=? AND id=?",
            ("llm_deferred_task", "task-corrupt"),
        ).fetchone()
        self.assertEqual(row[0], 1)

    def test_invalid_running_timeout_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "invalid_running_timeout"):
            DeferredTaskQueue(self.store, running_timeout_seconds=10)

    def test_list_returns_only_bounded_metadata(self):
        for index in range(3):
            self.queue.defer(
                task_id=f"task-{index}", purpose="market_analysis",
                payload_hash=self.payload_hash, reason="no_verified_free_capacity",
            )
        self.assertEqual(len(self.queue.list(limit=2)), 2)
        with self.assertRaises(ValueError):
            self.queue.list(limit=101)


if __name__ == "__main__":
    unittest.main()
