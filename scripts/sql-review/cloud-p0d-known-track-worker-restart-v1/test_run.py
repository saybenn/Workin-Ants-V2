from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import run
import variant


ROOT = Path(os.environ.get("WA_TRACK_WORKER_RESTART_CHECKOUT", Path(__file__).resolve().parents[3]))
STAMP = "2026-11-29T04:00:00.000Z"
EXPIRES = 1795924818000
LOCAL_PEER = r'''
import json,os,sys
records = json.loads(sys.argv[1])
for line in sys.stdin:
    phase = json.loads(line)['phase']
    if phase == 'FINISH':
        assert sys.stdin.read() == ''
    print(json.dumps(dict(records[phase], worker_pid=os.getpid())), flush=True)
    if phase == 'FINISH':
        sys.exit(0)
    print('WA_P0D_TRACK_RECOVERY_ACK|'+phase, flush=True)
sys.exit(1)
'''


def rendered_test(raw):
    if sha256(raw).hexdigest() != variant.TEST_SHA:
        raise ValueError(variant.BOUNDARY)
    phases_end = raw.index(b";\nconst start") + 1
    previous_phases = raw[raw.index(b"const phases = ["):phases_end]
    end = raw.index(b'console.log("known Track completion compiled protocol')
    return variant.replace_once(raw[:end], (
        (previous_phases,
         b'''const first = ["INIT", "CUSTOMER", "SCHEDULE", "CLAIM", "ENROLL", "FINISH"];
const replacement = ["INIT", "RECLAIM", "COMPLETE", "COMPLETE_AGAIN", "FINISH"];
const phases = [...first, ...replacement];'''),
        (b'  const commands = async function* () {\n    for (const item of phases) {',
         b'  const commands = async function* (sequence, restarted) {\n    for (const item of sequence) {'),
        (b'      const input = phase === "INIT" ? { phase, ...secrets } : { phase };',
         b'''      const input = phase !== "INIT" ? { phase } : restarted
        ? { phase, worker: secrets.worker, issuer: secrets.issuer, recorded_at: new Date(start).toISOString(),
          expired_ms: start + 18000 }
        : { phase, ...secrets };
      if (restarted && phase === "INIT" && mode === "expanded-init") input.app = secrets.app;'''),
        (b'    const code = await runKnownTrackRecoveryProof(commands(), (message) => {',
         b'''    const runStage = (sequence, restarted) => runKnownTrackRecoveryProof(commands(sequence, restarted), (message) => {'''),
        (b'    }, createPool, fixture, () => clock);\n    return { code, outputs, pools, committed, scopes, effects, subjects, protectedBindings };',
         b'''    }, createPool, fixture, () => clock);
    const initial = await runStage(first, false);
    const code = initial === 0 ? await runStage(replacement, true) : initial;
    return { code, outputs, pools, committed, scopes, effects, subjects, protectedBindings };'''),
        (b'  assert.equal(output.sequence, index);',
         b'  assert.equal(output.sequence, index < first.length ? index : index - first.length);'),
        (b'for (const refusal of ["OLD_FENCE", "COMPLETE_AGAIN"]) {',
         b'for (const refusal of ["COMPLETE_AGAIN"]) {'),
        (b'assert.equal(Object.keys(pass.committed).length, 8);', b'assert.equal(Object.keys(pass.committed).length, 7);'),
        (b'assert.equal(new Set(Object.values(pass.committed)).size, 8);', b'assert.equal(new Set(Object.values(pass.committed)).size, 7);'),
        (b'[179, 25, 20, 358, 20, 90, 90, 90]', b'[179, 25, 20, 358, 20, 90, 90]'),
        (b'["0", "0", "0", "1", "1", "1", "2", "2"]', b'["0", "0", "0", "1", "1", "2", "2"]'),
        (b'assert.equal(scopes.OLD_FENCE.fieldsDigest, "df23e64c633abb44fedc46da15ffdb9a6577115082254b308f0cb49258ae6e7e");\n', b''),
        (b'  ["old-still-live", "OLD_FENCE", "OUTCOME_UNCONFIRMED", "TRACK_LIVE_WORK", null],',
         b'  ["expanded-init", "INIT", "CREDENTIAL_FORMAT", undefined, undefined],'),
    )) + b'console.log("controlled worker replacement model and exact recovery controls passed");\n'


class Offline(unittest.TestCase):
    def test_rendered_workers_on_the_accepted_compiled_adapters(self):
        previous = ROOT / run.PRIOR / "child"
        recovery = run.predecessor(ROOT)
        track, _ = recovery.original(ROOT)
        work, _ = track.load_exact_work(ROOT)
        original = ROOT / recovery.ORIGINAL / "child"
        previous_receipt = json.loads((previous / "manifest.json").read_bytes())
        script_name = "known-track-recovery-child.mjs"
        with TemporaryDirectory() as directory:
            target = Path(directory)
            for name in previous_receipt["runtime_files"]:
                old = previous if name == "compiled/proof/complete-known-track-recovery.js" else original
                if name == script_name:
                    data = variant.child((previous / f"{name}.txt").read_bytes())
                else:
                    data = (old / work.logical_path(name)).read_bytes()
                output = target / name
                output.parent.mkdir(parents=True, exist_ok=True)
                output.write_bytes(data)
            test = target / "test.mjs"
            test.write_bytes(rendered_test((previous / "test-child.mjs.txt").read_bytes()))
            self.assertEqual(subprocess.check_output(["node", "-v"], text=True).strip(), "v24.22.1")
            result = subprocess.run(["node", str(test)], capture_output=True, text=True, timeout=20)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("controlled worker replacement model", result.stdout)

    def test_each_worker_requires_its_own_sequence_and_pid_receipts(self):
        recovery = run.predecessor(ROOT)
        _, old = recovery.original(ROOT)
        first = variant.worker_validator(recovery.recovery_protocol.bind(old), variant.FIRST)
        evidence = {"schema": variant.SCHEMA, "phase": "FINISH", "sequence": len(variant.FIRST) - 1,
                    "status": "PASS", "pools_closed": True, "assertion_promotions": 0, "worker_pid": 123}
        self.assertEqual(first.receipt(json.dumps(evidence).encode(), "FINISH", acknowledged=False, process_exit=0), evidence)
        for change in ({"worker_pid": True}, {"sequence": len(variant.REPLACEMENT) - 1}):
            with self.assertRaises(first.Held):
                first.receipt(json.dumps({**evidence, **change}).encode(), "FINISH", acknowledged=False, process_exit=0)
        with self.assertRaises(first.Held):
            first.receipt(json.dumps(evidence).encode(), "FINISH", acknowledged=False, process_exit=None)

    def test_second_process_starts_after_verified_first_exit_and_db_expiry(self):
        events = []

        def required(value, code):
            if not value:
                raise ValueError(code)

        def inherited(_raw, _root, _rules, sequence):
            def open_physical(_owner):
                events.append(("spawn", sequence))
                local = SimpleNamespace(closed=False, index=0)
                local.process = SimpleNamespace(poll=lambda: 0 if local.closed else None)

                def advance(phase, payload, _clock):
                    self.assertEqual(phase, sequence[local.index])
                    events.append((phase, json.loads(payload)))
                    local.index += 1
                    local.closed = phase == "FINISH"
                    return {"phase": phase, "status": "PASS" if local.closed else "READY",
                            "worker_pid": 101 if sequence is variant.FIRST else 102}

                local.advance = advance
                return local
            return open_physical

        S = SimpleNamespace(require=required)
        boundary = {"original_lease_deadline_ms": EXPIRES, "customer_recorded_at": STAMP,
                    "expiry_observed_at_db_ms": EXPIRES - 1}
        credentials = {"wa_app_runtime": "1" * 64, "wa_worker": "2" * 64, "wa_context_issuer": "3" * 64}
        owner = SimpleNamespace(name="proof", program=SimpleNamespace(passwords={"proof": credentials}),
                                report={"known_track": {"worker_replacement": boundary}})
        sessions = variant.session_type(b"", ROOT, S, inherited, variant.FIRST, variant.REPLACEMENT)
        pair = sessions(owner)
        for phase in variant.FIRST[:-1]:
            pair.advance(phase, variant.frame({"phase": phase}))
        with self.assertRaisesRegex(ValueError, variant.BOUNDARY):
            pair.advance("RESTART", b"{}\n", EXPIRES - 1)
        pair.advance("FIRST_EXIT", b"{}\n")
        with self.assertRaisesRegex(ValueError, variant.BOUNDARY):
            pair.advance("RESTART", b"{}\n", EXPIRES - 1)
        self.assertEqual(sum(phase == "spawn" for phase, _ in events), 1)
        boundary["expiry_observed_at_db_ms"] = EXPIRES
        pair.advance("RESTART", b"{}\n", EXPIRES)
        self.assertEqual(events[-2], ("spawn", variant.REPLACEMENT))
        self.assertEqual(events[-1], ("INIT", {"phase": "INIT", "worker": "2" * 64, "issuer": "3" * 64,
                                               "recorded_at": STAMP, "expired_ms": EXPIRES}))
        for phase in variant.REPLACEMENT[1:]:
            pair.advance(phase, variant.frame({"phase": phase}))
        self.assertTrue(pair.closed)
        self.assertEqual(pair.index, len(variant.PHASES))
        self.assertEqual((boundary["first_worker_pid"], boundary["replacement_worker_pid"]), (101, 102))
        self.assertEqual((boundary["first_exit_code"], boundary["replacement_exit_code"]), (0, 0))

    def test_actual_local_pipes_close_both_processes_at_the_exact_phase(self):
        recovery = run.predecessor(ROOT)
        track, original = recovery.original(ROOT)
        protocol = recovery.recovery_protocol.bind(original)
        work, _ = track.load_exact_work(ROOT)
        _, (basis, _, _) = work.load_smoke(ROOT).mechanism()
        bridge = recovery.recovery_bridge(track, ROOT, protocol)
        run.configure_transport(recovery, ROOT, protocol, bridge, SimpleNamespace(pair_expected=lambda *args: None))
        opened = []

        def record(phase, sequence, sample):
            base = {"schema": variant.SCHEMA, "phase": phase, "sequence": sequence.index(phase), "pools_closed": True}
            if phase == "INIT":
                return {**base, "status": "READY"}
            if phase == "FINISH":
                return {**base, "status": "PASS", "assertion_promotions": 0}
            lease = None
            detail = None
            if phase in protocol.CLAIMS:
                lease = {"fence": 1 if phase == "CLAIM" else 2, "deadline_ms": sample + protocol.LEASE_MS,
                         "lease_digest_sha256": "a" * 64}
            if phase in {"ENROLL", "COMPLETE", "COMPLETE_AGAIN"}:
                live = phase != "COMPLETE_AGAIN"
                detail = {"live_work_rows": int(live), "attempt_insert_count": int(phase == "ENROLL"),
                          "attachment_rows": int(live), "completion_rows": int(phase == "COMPLETE"),
                          "result_sha256": "b" * 64 if live else None, "live_work_at_ms": sample if live else None,
                          "injected_after_attachment": False}
            return {**base, "status": "PHASE_PASS", "outcome": protocol.OUTCOMES[phase], "lease": lease, "track": detail,
                    "runtime": {"pid": 201, "xid": "501", "terminal": "commit"},
                    "issuer": {"pid": 202, "xid": "502", "terminal": "commit",
                               "grant_id": "609d3eae-092b-45c0-ba08-57392420a970"}}

        def spawn(args, **options):
            self.assertEqual(args, ("exec", "-i", "--user", "65534:65534", "a" * 64, "/usr/bin/env", "-i", bridge.NODE,
                                    f"{bridge.REMOTE}/{bridge.ENTRY}", bridge.DRIVER))
            if opened:
                self.assertEqual(opened[0].poll(), 0)
            sequence, now = (variant.REPLACEMENT, EXPIRES + 1) if opened else (variant.FIRST, EXPIRES - protocol.LEASE_MS)
            transcript = {phase: record(phase, sequence, now) for phase in sequence}
            peer = subprocess.Popen([sys.executable, "-I", "-u", "-c", LOCAL_PEER, json.dumps(transcript)], **options)
            opened.append(peer)
            self.addCleanup(dispose, peer)
            return peer

        def dispose(peer):
            if peer.poll() is None:
                peer.terminate()
                peer.wait(timeout=3)
            for stream in (peer.stdin, peer.stdout, peer.stderr):
                stream.close()

        boundary = {"original_lease_deadline_ms": EXPIRES, "customer_recorded_at": STAMP,
                    "expiry_observed_at_db_ms": EXPIRES}
        credentials = {"wa_app_runtime": "1" * 64, "wa_worker": "2" * 64, "wa_context_issuer": "3" * 64}
        owner = SimpleNamespace(
            name="proof", resources=SimpleNamespace(cid="a" * 64), check_socket=lambda _code: None,
            docker=SimpleNamespace(argv=lambda *args: args),
            transport=SimpleNamespace(io=SimpleNamespace(Popen=spawn)),
            program=SimpleNamespace(passwords={"proof": credentials}, all_secrets=list(credentials.values())),
            report={"known_track": {"worker_replacement": boundary}},
        )
        raw = basis.S.pinned(ROOT, bridge.APP_PIPE, bridge.APP_PIPE_SHA)
        pair = bridge.session_type(raw, ROOT, basis.S, protocol)(owner)
        clocks = {"CLAIM": EXPIRES - protocol.LEASE_MS, "RESTART": EXPIRES, "RECLAIM": EXPIRES + 1}
        for phase in variant.PHASES:
            payload = variant.frame({"phase": phase}) if phase == "INIT" else protocol.phase_message(phase, clocks.get(phase))
            observed = pair.advance(phase, payload, clocks.get(phase))
            self.assertEqual(observed["phase"], variant.ALIASES.get(phase, phase))
        self.assertEqual(len(opened), 2)
        self.assertTrue(pair.closed)
        self.assertEqual((boundary["first_worker_pid"], boundary["replacement_worker_pid"]),
                         (opened[0].pid, opened[1].pid))
        self.assertTrue(all(stream.closed for peer in opened for stream in (peer.stdin, peer.stdout, peer.stderr)))
