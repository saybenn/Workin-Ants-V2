"""Offline checks for the known Identity resource owner and phase boundaries."""

from contextlib import nullcontext
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

import fixture
import protocol
import run

ROOT = Path(os.environ.get("WA_KNOWN_IDENTITY_TEST_ROOT", Path(__file__).resolve().parents[3]))
IDS = ("50fa5d51-e23b-4a18-8b90-6aa5a80216c1", "ba055c3e-dc2e-40f4-8ee7-c9ad4dc87dab")
MODEL = r'''
import json, sys
records, mode = json.loads(sys.argv[1]), sys.argv[2]
for line in sys.stdin:
    phase = json.loads(line)['phase']
    if mode == 'stderr':
        print('unretained diagnostic', file=sys.stderr, flush=True)
    if phase == 'FINISH':
        assert sys.stdin.read() == ''
        print(json.dumps(records[phase]), flush=True)
        sys.exit(0)
    print(json.dumps(records[phase]), flush=True)
    print('WA_P0E_IDENTITY_ACK|'+phase, flush=True)
'''


def model_record(phase):
    value = {"schema": protocol.SCHEMA, "phase": phase, "sequence": protocol.PHASES.index(phase), "pools_closed": True}
    if phase == "INIT":
        return {**value, "status": "READY"}
    if phase == "FINISH":
        return {**value, "status": "PASS", "assertion_promotions": 0}
    revoked = phase == "BOUND_GRANT_REVOKED"
    grant = IDS[revoked]
    return {**value, "status": "PHASE_PASS", "runtime": {"pid": 311 if revoked else 301, "xid": "103" if revoked else "101", "terminal": "commit"},
            "issuer": {"pid": 312 if revoked else 302, "xid": "104" if revoked else "102", "terminal": "commit", "grant_id": grant},
            "revocation": {"pid": 313, "xid": "105", "terminal": "commit", "grant_id": grant, "immutable_sha256": "a" * 64,
                           "revoked_at_ms": 1790000002500} if revoked else None,
            "outcome": "unavailable" if revoked else "confirmed", "bound": True, "read_rows": 0 if revoked else 1}


class Offline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work, cls.bridge = run.load_work(ROOT)
        smoke = cls.work.load_smoke(ROOT)
        renewal, modules = smoke.mechanism()
        cls.S = modules[0].S
        cls.Owner = run.owner_type(ROOT, (cls.work, cls.bridge, smoke, renewal, modules))
        cls.Session = cls.bridge.session_type(cls.S.pinned(ROOT, cls.bridge.APP_PIPE, cls.bridge.APP_PIPE_SHA), ROOT, cls.S, protocol)
        cls.tables = cls.S.unique_json((ROOT / cls.work.APP_FIXTURE).read_bytes())["setup_expected_counts"]

    def test_exact_fixture_projection(self):
        pins = {}
        history = fixture.prior(ROOT, pins, self.S)
        self.assertEqual(history["provenance_status"], "HISTORICAL_FIXTURE_READ_ONLY")
        projected = fixture.source_projection(pins[fixture.OLD_SQL])
        self.assertEqual(projected, (run.SCRIPT / "seed.sql").read_bytes())
        self.assertEqual(projected.count(b"INSERT INTO"), 3)
        self.assertEqual(projected.count(b"DISABLE TRIGGER owner_commit"), 3)
        self.assertEqual(projected.count(b"ENABLE TRIGGER owner_commit"), 3)
        with self.assertRaisesRegex(ValueError, fixture.CODE):
            fixture.source_projection(pins[fixture.OLD_SQL].replace(fixture.ACCOUNT.encode(), b"bad"))

    def test_exact_bounded_pipe_and_eof(self):
        owner = self.owner("pass")
        session = self.Session(owner)
        self.addCleanup(self.close, session)
        for phase in protocol.PHASES:
            payload = b'{"phase":"INIT"}\n' if phase == "INIT" else protocol.phase_message(phase)
            self.assertEqual(session.advance(phase, payload), model_record(phase))
        self.assertTrue(session.closed)
        self.assertEqual(session.process.poll(), 0)
        self.assertFalse(owner.transport.unknown)
        self.assertFalse(session.readers)

    def test_unexpected_raw_child_stderr_latches_unknown(self):
        owner = self.owner("stderr")
        session = self.Session(owner)
        self.addCleanup(self.close, session)
        with self.assertRaisesRegex(RuntimeError, self.bridge.BRIDGE):
            session.advance("INIT", b'{"phase":"INIT"}\n')
        self.assertTrue(owner.transport.unknown and owner.docker.remote_unknown)
        self.assertTrue(all(pipe.closed for pipe in (session.process.stdin, session.process.stdout, session.process.stderr)))

    def test_wrong_read_or_revoke_result_stops(self):
        phase = "BOUND_GRANT_REVOKED"
        row = model_record(phase)
        parse = lambda value: protocol.receipt(json.dumps(value).encode(), phase, acknowledged=True, process_exit=None)
        self.assertEqual(parse(row), row)
        for key, replacement in (("read_rows", 1), ("bound", False), ("revocation", None)):
            wrong = {**row, key: replacement}
            with self.subTest(key=key), self.assertRaisesRegex(protocol.Held, protocol.VALIDATION):
                parse(wrong)
        wrong = deepcopy(row)
        wrong["revocation"]["xid"] = wrong["issuer"]["xid"]
        with self.assertRaises(protocol.Held):
            parse(wrong)

    def test_separate_grant_append_and_revocation_only(self):
        initial = None
        sequence = (*run.READ_PHASES[:2], *protocol.PHASES)
        xids = set()
        for phase in sequence:
            current = self.snapshot(phase)
            self.work.full42(current["full42"], self.tables, self.S)
            run.scope_shape(current["scope"], self.S)
            run.compare(phase, current, initial, model_record(phase) if phase in protocol.PHASES else None, xids, self.S)
            initial = current
        self.assertEqual(xids, {"101", "102", "103", "104", "105"})
        for defect in ("fixture", "digest", "xid", "existing"):
            current = self.snapshot("BOUND_GRANT_REVOKED")
            if defect == "fixture":
                current["full42"]["app.auth_provider_accounts"]["rows_sha256"] = "e" * 64
            elif defect == "digest":
                current["scope"]["grants"][1]["immutable_sha256"] = "f" * 64
            elif defect == "xid":
                current["scope"]["grants"][1]["mutation_xid"] = "104"
            else:
                current["scope"]["grants"][0]["row_sha256"] = "f" * 64
            with self.subTest(defect=defect), self.assertRaisesRegex(self.S.Held, run.STATE):
                run.compare("BOUND_GRANT_REVOKED", current, self.snapshot("ACTIVE"), model_record("BOUND_GRANT_REVOKED"), {"101", "102"}, self.S)

    def test_missing_global_backend_probe_latches_unknown(self):
        runner = self.Owner.__new__(self.Owner)
        runner.program = SimpleNamespace(_RequiredSafetyBoundary=Mock(return_value=nullcontext()))
        runner.report = {"known_identity": {"closure_probes": {}}}
        runner.name = "absent_test_target"
        runner.sticky = Mock()
        with self.assertRaisesRegex(self.S.Held, run.CLOSE):
            with runner.closed("MODEL"):
                pass
        runner.sticky.assert_called_once_with()
        self.assertEqual(runner.report["known_identity"]["closure_probes"], {"MODEL": False})

    def snapshot(self, phase):
        born = phase != "UNBORN"
        count = 2 if phase in {"BOUND_GRANT_REVOKED", "FINISH"} else int(phase == "ACTIVE")
        table_counts = {name: count if name == run.GRANTS else int(born and name in fixture.TABLES) for name in self.tables}
        grants = []
        for index in range(count):
            data = model_record("BOUND_GRANT_REVOKED" if index else "ACTIVE")
            grants.append({"id": IDS[index], "target_id": fixture.ACCOUNT, "principal": fixture.USER, "target_kind": fixture.KIND,
                           "role": "wa_app_runtime", "issuer": "wa_context_issuer", "owner": fixture.OWNER, "action": fixture.ACTION,
                           "purpose": fixture.PURPOSE, "service_principal_null": True, "security_generation": 0, "source_generation": 0,
                           "metadata_exact": True, "runtime_pid": data["runtime"]["pid"], "runtime_xid": data["runtime"]["xid"],
                           "mutation_xid": "105" if index else "102", "policy": run.POLICY, "field_count": 17, "fields_sha256": fixture.FIELDS_SHA,
                           "row_sha256": str(index + 1) * 64, "immutable_sha256": "a" * 64, "revoked_at_ms": 1790000002500 if index else None})
        scope = {"fixture": {"xid": "100", "coherent": True} if born else None, "grants": grants,
                 "distinct_grant_tokens": count, "restricted_clients": 0}
        digest = lambda n, table: self.S.sha((table + str(n)).encode()) if n else self.S.sha(b"[]")
        return {"scope": scope, "full42": {name: {"count": n, "rows_sha256": digest(n, name)} for name, n in table_counts.items()}}

    def owner(self, mode):
        owner = SimpleNamespace(resources=SimpleNamespace(cid="b" * 64), report={"stage": "MODEL"}, check_socket=Mock(),
                                program=SimpleNamespace(all_secrets=[], _required_safety_first_exception=Mock()))
        records = {phase: model_record(phase) for phase in protocol.PHASES}

        def popen(args, **options):
            self.assertEqual(args, ["exec", "-i", "--user", "65534:65534", owner.resources.cid, "/usr/bin/env", "-i",
                                    self.bridge.NODE, f"{self.bridge.REMOTE}/{run.NODE_MAIN}", self.bridge.DRIVER])
            return subprocess.Popen([sys.executable, "-I", "-c", MODEL, json.dumps(records), mode], **options)

        owner.transport = SimpleNamespace(unknown=False, io=SimpleNamespace(Popen=popen))
        owner.docker = SimpleNamespace(argv=lambda *args: list(args), remote_unknown=False)
        owner.sticky = lambda: self.Owner.sticky(owner)
        return owner

    @staticmethod
    def close(session):
        try:
            session.terminate_unconfirmed()
        except RuntimeError:
            pass
