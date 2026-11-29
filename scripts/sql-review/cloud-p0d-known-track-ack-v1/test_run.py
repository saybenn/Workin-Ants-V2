"""Verify commit acknowledgment framing and the compiled module on a driver double."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import run
import variant


ROOT = Path(os.environ.get("WA_TRACK_ACK_TEST_ROOT", Path(__file__).resolve().parents[3]))
BASE = ROOT / run.PRIOR / "child"


class Offline(unittest.TestCase):
    def test_exact_source(self):
        source = (BASE / "known-track-child.mjs.txt").read_bytes()
        self.assertEqual(variant.child(source), variant.child(source))
        with self.assertRaises(ValueError):
            variant.child(source + b"\n")

    def test_receipt_requires_acknowledged_commit_withheld_from_owner(self):
        _, protocol = run.original(ROOT)
        variant.bind_protocol(protocol)
        record = {
            "schema": variant.SCHEMA, "phase": "ENROLL", "sequence": 4, "status": "PHASE_PASS",
            "pools_closed": True, "outcome": "unconfirmed", "lease": None,
            "runtime": {"pid": 100, "xid": "201", "terminal": "commit"},
            "issuer": {"pid": 101, "xid": "202", "terminal": "commit",
                       "grant_id": "13ec022b-0a0d-4ada-9c05-ed4e11faa1dc"},
            "track": {"result_sha256": "a" * 64, "live_work_at_ms": 1795917000000, "live_work_rows": 1,
                      "attempt_insert_count": 1, "attachment_rows": 1, "injected_after_attachment": False,
                      "withheld_ack": variant.FAULT},
        }

        def parse(body):
            return protocol.receipt(json.dumps(body).encode(), "ENROLL", acknowledged=True, process_exit=None)

        self.assertEqual(parse(record), record)
        for proof in (None, {**variant.FAULT, "driver_commit_acknowledged": 1},
                      {**variant.FAULT, "application_received_commit_ack": True},
                      {**variant.FAULT, "worker_pool_closed_before_return": False}):
            with self.subTest(proof=proof), self.assertRaises(protocol.Held):
                parse({**record, "track": {**record["track"], "withheld_ack": proof}})
        with self.assertRaises(protocol.Held):
            parse({**record, "outcome": "enrolled"})

    def test_compiled_module(self):
        release = json.loads((BASE / "manifest.json").read_bytes())
        node = Path(shutil.which("node")).resolve()
        self.assertEqual(hashlib.sha256(node.read_bytes()).hexdigest(), release["node"]["sha256"])
        with tempfile.TemporaryDirectory(dir="/workspace/scratch", prefix="wa-track-ack-model.") as directory:
            target = Path(directory)
            for name, pin in release["runtime_files"].items():
                origin = BASE / (f"{name}.txt" if name.endswith((".mjs", ".js")) else name)
                data = origin.read_bytes()
                self.assertEqual(pin, {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
                if name == "known-track-child.mjs":
                    name, data = variant.ENTRY, variant.child(data)
                file = target / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(data)
            test = target / "test-child.mjs"
            test.write_bytes(variant.test_child((BASE / "test-child.mjs.txt").read_bytes()))
            result = subprocess.run([str(node), "--test", str(test)], cwd=target, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("Compiled Track application commit acknowledgment controls passed on driver doubles", result.stdout)


if __name__ == "__main__":
    unittest.main()
