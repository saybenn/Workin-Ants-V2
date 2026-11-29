"""Offline tests for the first-Free Track phase and evidence boundaries."""

from contextlib import nullcontext
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import protocol
import run

ROOT = Path(os.environ.get("WA_KNOWN_TRACK_TEST_ROOT", Path(__file__).resolve().parents[3]))
CLOCK = 1790000000000
GID = "1a528a66-cf34-4c35-bc85-e8418962db31"
SCRIPT = r'''
import json,sys
records, mode = json.loads(sys.argv[1]), sys.argv[2]
for line in sys.stdin:
    phase = json.loads(line)['phase']
    if mode == 'ambiguous' and phase == 'CUSTOMER':
        print(json.dumps(dict(records[phase],phase=phase,status='STOPPED',code='OWNER_COMMIT_UNCONFIRMED',
                    outcome_unconfirmed=True,diagnostic={'step':'TRACK_ATTACHMENT','rows':1,'sqlstate':None})),flush=True)
        sys.exit(1)
    if mode == 'stderr':
        print('unretained fixture diagnostic', file=sys.stderr, flush=True)
    if phase == 'FINISH':
        assert sys.stdin.read() == ''
        print(json.dumps(records[phase]),flush=True)
        sys.exit(0)
    print(json.dumps(records[phase]),flush=True)
    print('WA_P0D_TRACK_ACK|'+phase,flush=True)
'''


def model_record(phase):
    value = {"schema": protocol.SCHEMA, "phase": phase, "sequence": protocol.PHASES.index(phase), "pools_closed": True}
    if phase == "INIT":
        return {**value, "status": "READY"}
    if phase == "FINISH":
        return {**value, "status": "PASS", "assertion_promotions": 0}
    lease = {"fence": 1, "deadline_ms": CLOCK + 18000, "lease_digest_sha256": "d" * 64} if phase in protocol.CLAIMS else None
    track = None
    if phase in protocol.TRACK_PHASES:
        track = {"result_sha256": None if phase in {"LATE_FAILURE", "STALE"} else "c" * 64,
                 "live_work_at_ms": None if phase == "STALE" else CLOCK + 1500,
                 "live_work_rows": 0 if phase == "STALE" else 1,
                 "attempt_insert_count": 0 if phase in {"REPLAY", "STALE"} else 1,
                 "attachment_rows": 0 if phase == "STALE" else 1,
                 "injected_after_attachment": phase == "LATE_FAILURE"}
    return {**value, "status": "PHASE_PASS", "outcome": protocol.OUTCOMES[phase], "lease": lease, "track": track,
            "runtime": {"pid": 320, "xid": "701", "terminal": "rollback" if phase == "LATE_FAILURE" else "commit"},
            "issuer": {"pid": 321, "xid": "702", "terminal": "commit", "grant_id": GID}}


def stop_record():
    return {"schema": protocol.SCHEMA, "phase": "CUSTOMER", "sequence": 1, "pools_closed": True, "status": "STOPPED",
            "code": "OWNER_COMMIT_UNCONFIRMED", "outcome_unconfirmed": True,
            "diagnostic": {"step": "TRACK_ATTACHMENT", "rows": 1, "sqlstate": None}}


class Offline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        work, cls.bridge = run.load_exact_work(ROOT)
        smoke = work.load_smoke(ROOT)
        renewal, modules = smoke.mechanism()
        cls.S = modules[0].S
        observer = cls.S.module(run.SCRIPT, "verify_observer.py", (run.SCRIPT / "verify_observer.py").read_bytes())
        cls.Owner = run.owner_type(ROOT, (work, cls.bridge, observer, smoke, renewal, modules))
        cls.Session = cls.bridge.session_type(cls.S.pinned(ROOT, cls.bridge.APP_PIPE, cls.bridge.APP_PIPE_SHA), ROOT, cls.S, protocol)

    def test_main_exchanges_exact_acks_and_final_eof(self):
        owner, spawned = self.mock_process("complete")
        session = self.Session(owner)
        self.addCleanup(self.dispose, session)
        for phase in protocol.PHASES:
            server_ms = CLOCK if phase in protocol.CLOCK_PHASES else None
            payload = b'{"phase":"INIT"}\n' if phase == "INIT" else protocol.phase_message(phase, server_ms)
            self.assertEqual(session.advance(phase, payload, server_ms), model_record(phase))
        self.assertEqual(len(spawned), 1)
        self.assertEqual(session.process.poll(), 0)
        self.assertTrue(session.closed)
        self.assertFalse(owner.transport.unknown)
        self.assertFalse(session.readers)

    def test_injected_failure_and_stale_evidence_are_exact(self):
        for phase, altered in (("LATE_FAILURE", {"injected_after_attachment": False}),
                               ("REPLAY", {"attempt_insert_count": 1}), ("STALE", {"live_work_rows": 1})):
            with self.subTest(phase=phase):
                result = model_record(phase)
                server = CLOCK if phase == "STALE" else None
                self.assertEqual(protocol.receipt(json.dumps(result).encode(), phase, acknowledged=True,
                                                  process_exit=None, server_ms=server), result)
                result["track"].update(altered)
                with self.assertRaisesRegex(protocol.Held, protocol.VALIDATION):
                    protocol.receipt(json.dumps(result).encode(), phase, acknowledged=True, process_exit=None, server_ms=server)
        result = model_record("LATE_FAILURE")
        result["runtime"]["terminal"] = "commit"
        with self.assertRaises(protocol.Held):
            protocol.receipt(json.dumps(result).encode(), "LATE_FAILURE", acknowledged=True, process_exit=None)

    def test_typed_uncertain_stop_precedes_backend_cleanup(self):
        owner, _ = self.mock_process("ambiguous")
        session = self.Session(owner)
        self.addCleanup(self.dispose, session)
        session.advance("INIT", b'{"phase":"INIT"}\n')
        actual = session.advance("CUSTOMER", protocol.phase_message("CUSTOMER"))
        self.assertEqual(actual, stop_record())
        self.assertEqual(session.process.poll(), 1)
        self.assertTrue(session.closed)
        runner = self.Owner.__new__(self.Owner)
        runner.transport, runner.docker = owner.transport, owner.docker
        runner.program = SimpleNamespace(save=Mock(), _required_safety_first_exception=Mock(), write_safe=Mock())
        runner.report = {"known_track": {"phases": {"CUSTOMER": {}}}}
        runner.closed = Mock(return_value=nullcontext())
        session = SimpleNamespace(advance=Mock(return_value=actual))
        with self.assertRaisesRegex(self.S.Held, run.STOP):
            runner.invoke(session, "CUSTOMER", protocol.phase_message("CUSTOMER"), None)
        self.assertTrue(owner.transport.unknown and owner.docker.remote_unknown)
        self.assertEqual(runner.program.write_safe.call_args.args, ("known-track-customer-node.json", actual))

    def test_unretained_stderr_makes_process_sticky(self):
        owner, _ = self.mock_process("stderr")
        session = self.Session(owner)
        self.addCleanup(self.dispose, session)
        with self.assertRaisesRegex(RuntimeError, self.bridge.BRIDGE):
            session.advance("INIT", b'{"phase":"INIT"}\n')
        self.assertTrue(owner.transport.unknown and owner.docker.remote_unknown)
        self.assertTrue(all(pipe.closed for pipe in (session.process.stdin, session.process.stdout, session.process.stderr)))

    def test_stale_clock_preserves_row_and_waits_within_session(self):
        runner = self.Owner.__new__(self.Owner)
        runner.program = SimpleNamespace(save=Mock())
        runner.report = {"known_track": {"phases": {"STALE": {}}}}
        runner.closed = Mock(return_value=nullcontext())
        runner.active_node = SimpleNamespace(limit=Mock())
        # Reuse the actual observer's typed shape, changing only clocks across the same committed lease.
        group = {key: None for key in ("xid", "rows_sha256", "result_digest")}
        group.update(count=0, distinct_xids=0, coherent=False)
        work = {"id": GID, "state": "leased", "identity_exact": True, "mutation_xid": "501",
                "live": True, "deadline_ms": CLOCK + 2000, "fence": 1, "attempt": 1, "effect_id": GID,
                **dict.fromkeys(("row_sha256", "identity_sha256", "without_attachment_sha256", "lease_digest_sha256"), "d" * 64)}
        case = {"customer": {**group, "recorded_at": None}, "track": group, "work": work}
        current = {"server_ms": CLOCK, "restricted_clients": 0, "cases": {"primary": case, "rollback": {**case, "work": None}},
                   "seed": dict.fromkeys(("users_exact", "service_exact", "catalog_exact"), True)}
        expired = deepcopy(current)
        expired["server_ms"] = CLOCK + 2200
        expired["cases"]["primary"]["work"]["live"] = False
        runner.closed_record = Mock(side_effect=[current, expired])
        with patch.object(run.time, "sleep") as wait:
            self.assertEqual(runner.clock("STALE", {"scope": current}), CLOCK + 2200)
        wait.assert_called_once_with(2.25)
        runner.active_node.limit.assert_called_once_with(3.25)
        drift = deepcopy(expired)
        drift["cases"]["primary"]["work"]["row_sha256"] = "e" * 64
        runner.closed_record = Mock(return_value=drift)
        with self.assertRaisesRegex(self.S.Held, run.CLOCK):
            runner.clock("STALE", {"scope": current})
        self.assertEqual(runner.report["known_track"]["phases"]["STALE"]["db_clock_samples"], [CLOCK + 2200])

    def test_missing_global_proof_latches_uncertainty(self):
        runner = self.Owner.__new__(self.Owner)
        runner.name = "no_target"
        runner.program = SimpleNamespace(_RequiredSafetyBoundary=Mock(return_value=nullcontext()))
        runner.report = {"known_track": {"closure_probes": {}}}
        runner.sticky = Mock()
        with self.assertRaisesRegex(self.S.Held, run.CLOSE):
            with runner.closed("MODEL"):
                pass
        runner.sticky.assert_called_once_with()
        self.assertEqual(runner.report["known_track"]["closure_probes"]["MODEL"], [False])

    def mock_process(self, mode):
        spawn = []
        owner = SimpleNamespace(resources=SimpleNamespace(cid="b" * 64), report={"stage": "MODEL"}, check_socket=Mock(),
                                program=SimpleNamespace(all_secrets=["f" * 64], _required_safety_first_exception=Mock()))
        records = {phase: model_record(phase) for phase in protocol.PHASES}
        if mode == "ambiguous":
            for field in ("outcome", "lease", "runtime", "issuer", "track"):
                del records["CUSTOMER"][field]

        def popen(args, **options):
            spawn.append(args)
            self.assertEqual(args, ["exec", "-i", "--user", "65534:65534", owner.resources.cid, "/usr/bin/env", "-i",
                                    self.bridge.NODE, self.bridge.REMOTE + "/known-track-child.mjs", self.bridge.DRIVER])
            return subprocess.Popen([sys.executable, "-I", "-c", SCRIPT, json.dumps(records), mode], **options)

        owner.transport = SimpleNamespace(unknown=False, io=SimpleNamespace(Popen=popen))
        owner.docker = SimpleNamespace(argv=lambda *args: list(args), remote_unknown=False)
        owner.sticky = lambda: self.Owner.sticky(owner)
        return owner, spawn

    @staticmethod
    def dispose(session):
        try:
            session.terminate_unconfirmed()
        except RuntimeError:
            pass
