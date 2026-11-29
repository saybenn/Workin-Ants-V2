from pathlib import Path
import json
import os
import unittest

import recovery_protocol
import run
import verify_recovery


class Offline(unittest.TestCase):
    def setUp(self):
        root = Path(os.environ.get("WA_TRACK_RECOVERY_CHECKOUT", Path(__file__).resolve().parents[3]))
        self.root = root
        _, protocol = run.original(root)
        self.protocol = recovery_protocol.bind(protocol)

    def outcome(self, phase, track=None, lease=None):
        return {
            "schema": self.protocol.SCHEMA, "phase": phase, "sequence": self.protocol.PHASES.index(phase),
            "status": "PHASE_PASS", "pools_closed": True, "outcome": self.protocol.OUTCOMES[phase], "lease": lease,
            "runtime": {"pid": 110, "xid": "401", "terminal": "commit"},
            "issuer": {"pid": 111, "xid": "402", "terminal": "commit", "grant_id": "609d3eae-092b-45c0-ba08-57392420a970"},
            "track": track,
        }

    def review(self, result, *, clock=None):
        return self.protocol.receipt(json.dumps(result).encode(), result["phase"], acknowledged=True,
                                     process_exit=None, server_ms=clock)

    def test_reclaim_fence_and_deadline(self):
        sample = 1795910000000
        lease = {"fence": 2, "deadline_ms": sample + self.protocol.LEASE_MS, "lease_digest_sha256": "a" * 64}
        result = self.outcome("RECLAIM", lease=lease)
        self.assertEqual(self.review(result, clock=sample), result)
        lease["fence"] = 1
        with self.assertRaises(self.protocol.Held):
            self.review(result, clock=sample)

    def test_exact_completion_and_refusals(self):
        complete = {"live_work_rows": 1, "attempt_insert_count": 0, "attachment_rows": 1, "completion_rows": 1,
                    "result_sha256": "b" * 64, "live_work_at_ms": 1795910000000, "injected_after_attachment": False}
        self.review(self.outcome("COMPLETE", track=complete))
        with self.assertRaises(self.protocol.Held):
            self.review(self.outcome("COMPLETE", track={**complete, "completion_rows": 0}))
        refused = {**complete, "live_work_rows": 0, "attachment_rows": 0, "completion_rows": 0,
                   "result_sha256": None, "live_work_at_ms": None}
        for phase in ("OLD_FENCE", "COMPLETE_AGAIN"):
            self.review(self.outcome(phase, track=refused))
            with self.assertRaises(self.protocol.Held):
                self.review(self.outcome(phase, track={**refused, "live_work_rows": 1}))

    def test_projected_original_effect_fence_and_terminal_work(self):
        from pglast import parse_sql
        old = (self.root / run.ORIGINAL / "observe.sql").read_bytes()
        new = verify_recovery.recovery_sql(old)
        self.assertIn(b"w.state IN ('leased','completed')", new)
        self.assertIn(b"e.fence=1", new)
        self.assertEqual(len(parse_sql(new.decode())), 4)
        with self.assertRaises(ValueError):
            verify_recovery.recovery_sql(new)


if __name__ == "__main__":
    unittest.main()
