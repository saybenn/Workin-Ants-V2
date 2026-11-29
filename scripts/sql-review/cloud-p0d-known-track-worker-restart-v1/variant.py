"""Bind the accepted Track proof to a controlled two-process restart."""

from hashlib import sha256
import json
import re


CHILD_SHA = "481870a52773aa69464230b0c418bba1cfc8cbf5b7563db33f3197ad7c66de73"
TEST_SHA = "8a43a65f9de192b64c0e326429b47255e809eac355f6626d45285d7a4779a7fe"
SCHEMA = "workinants.p0d-known-track-worker-restart-node.v1"
FIRST = ("INIT", "CUSTOMER", "SCHEDULE", "CLAIM", "ENROLL", "FINISH")
REPLACEMENT = ("INIT", "RECLAIM", "COMPLETE", "COMPLETE_AGAIN", "FINISH")
PHASES = (*FIRST[:-1], "FIRST_EXIT", "RESTART", *REPLACEMENT[1:])
ALIASES = {"FIRST_EXIT": "FINISH", "RESTART": "INIT"}
STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{3}Z")
BOUNDARY = "P0D_KNOWN_TRACK_WORKER_RESTART_BOUNDARY_UNCONFIRMED"


def replace_once(raw, replacements):
    for old, new in replacements:
        if raw.count(old) != 1:
            raise ValueError(BOUNDARY)
        raw = raw.replace(old, new)
    return raw


def child(raw):
    if sha256(raw).hexdigest() != CHILD_SHA:
        raise ValueError(BOUNDARY)
    start = raw.index(b"const sequence = [")
    end = raw.index(b"\n];", start) + len(b"\n];")
    credential_start = raw.index(b"function credentials(")
    credential_end = raw.index(b"\nfunction command(", credential_start)
    return replace_once(raw, (
        (raw[start:end], b'''const first = [
  ["CUSTOMER", "app", "customer", "created"],
  ["SCHEDULE", "app", "schedule", "scheduled"],
  ["CLAIM", "worker", "claim", "claimed"],
  ["ENROLL", "worker", "track", "enrolled"],
];
const replacement = [
  ["RECLAIM", "worker", "claim", "claimed"],
  ["COMPLETE", "worker", "complete", "completed"],
  ["COMPLETE_AGAIN", "worker", "complete", "unavailable"],
];'''),
        (raw[credential_start:credential_end], br'''function credentials(line) {
  const initial = /^\{"phase":"INIT","app":"([0-9a-f]{64})","worker":"([0-9a-f]{64})","issuer":"([0-9a-f]{64})"\}$/.exec(line ?? "");
  if (initial) {
    need(new Set(initial.slice(1)).size === 3, "CREDENTIAL_FORMAT");
    return { app: initial[1], worker: initial[2], issuer: initial[3] };
  }
  const restored = /^\{"phase":"INIT","worker":"([0-9a-f]{64})","issuer":"([0-9a-f]{64})","recorded_at":"([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{3}Z)","expired_ms":([1-9][0-9]{12})\}$/.exec(line ?? "");
  need(restored && restored[1] !== restored[2], "CREDENTIAL_FORMAT");
  const recordedAt = restored[3];
  const issued = Date.parse(recordedAt);
  const expired = Number(restored[4]);
  need(Number.isSafeInteger(issued) && new Date(issued).toISOString() === recordedAt && issued < expired, "CREDENTIAL_FORMAT");
  return { worker: restored[1], issuer: restored[2], restored: { recordedAt, expiresAt: new Date(expired) } };
}
'''),
        (b'const schema = "workinants.p0d-known-track-recovery-node.v1";', f'const schema = "{SCHEMA}";'.encode()),
        (b'    secrets = credentials((await lines.next()).value);\n    report("READY", {});\n'
         b'    for (const [wanted, login, kind, expected] of sequence) {', b'''    secrets = credentials((await lines.next()).value);
    const restored = secrets.restored;
    const spec = fixture.cases.primary;
    if (restored) {
      // The host provides only the timestamp from its verified Customer receipt.
      // Every identifier and policy-relevant field comes from the pinned synthetic fixture.
      const { target, request, fingerprint } = spec.customer;
      state.value = checkedCustomer({
        customerProfileId: target.customerProfileId, userId: target.userId, lifecycle: "active", sourceToken: "0",
        receipt: { id: target.receiptId, owner: trackScope.customerOwner, semanticKey: request.semanticKey,
          fingerprint, sourceToken: "0", recordedAt: restored.recordedAt },
      }, spec.customer);
      state.predecessor = { fence: 1n, expiresAt: restored.expiresAt };
      state.resultDigest = hash(JSON.stringify(["enrolled", "0", spec.rows.enrollment]));
    }
    report("READY", {});
    for (const [wanted, login, kind, expected] of restored ? replacement : first) {'''),
        (b'      const spec = fixture.cases.primary;\n      const isTrack', b'      const isTrack'),
        (b'      const current = phase === "OLD_FENCE" ? state.initialLease : state.lease;\n'
         b'      const enrollment = isTrack ? knownEnrollment(fixture, spec, state.value, current) : null;\n'
         b'      const previous = phase === "RECLAIM" ? state.lease : null;',
         b'      const enrollment = isTrack ? knownEnrollment(fixture, spec, state.value, state.lease) : null;\n'
         b'      const previous = phase === "RECLAIM" ? state.predecessor : null;'),
        (b'      const effectFence = state.initialLease?.fence;', b'      const effectFence = state.predecessor?.fence;'),
        (b'          if (phase === "CLAIM") state.initialLease = state.lease;\n', b''),
        (b'    state.lease = state.initialLease = undefined;', b'    state.lease = state.predecessor = undefined;'),
        (b'    && (!previous || previous.token !== lease.token && previous.expiresAt < lease.expiresAt)',
         b'    && (!previous || previous.expiresAt < lease.expiresAt)'),
        (b'    stdout.write(JSON.stringify(value) + "\\n" + ack);',
         b'    stdout.write(JSON.stringify({ ...value, worker_pid: process.pid }) + "\\n" + ack);'),
    ))


def worker_validator(previous, phases):
    """Validate each physical pipe using its own sequence and actual exit."""
    previous.SCHEMA = SCHEMA
    previous.PHASES = phases
    prior_receipt = previous.receipt

    def receipt(raw, phase, **confirmation):
        value = previous.parse(raw)
        previous.need(type(value) is dict and "worker_pid" in value)
        pid = value.pop("worker_pid")
        previous.need(type(pid) is int and 0 < pid < 2**31)
        checked = prior_receipt(json.dumps(value, separators=(",", ":")).encode(), phase, **confirmation)
        return {**checked, "worker_pid": pid}

    previous.receipt = receipt
    return previous


def frame(value):
    return (json.dumps(value, separators=(",", ":")) + "\n").encode("ascii")


def session_type(raw, root, S, inherited, first_validator, replacement_validator):
    """Translate two observed pipe sessions into one outer proof sequence."""
    open_first = inherited(raw, root, S, first_validator)
    open_replacement = inherited(raw, root, S, replacement_validator)

    class Sessions:
        def __init__(self, owner):
            self.owner = owner
            self.first = open_first(owner)
            self.replacement = None
            self.first_pid = None
            self.replacement_pid = None
            self.index = 0

        @property
        def first_exited(self):
            return (self.first.closed and self.first.process.poll() == 0 and self.first.index == len(FIRST)
                    and self.first_pid is not None)

        @property
        def closed(self):
            return (self.first_exited and self.replacement is not None and self.replacement.closed
                    and self.replacement.process.poll() == 0 and self.replacement.index == len(REPLACEMENT)
                    and self.replacement_pid is not None)

        def limit(self, seconds):
            return (self.replacement or self.first).limit(seconds)

        def advance(self, phase, payload, server_ms=None):
            S.require(self.index < len(PHASES) and phase == PHASES[self.index], BOUNDARY)
            state = self.owner.report["known_track"]
            local_phase = ALIASES.get(phase, phase)
            if phase == "FIRST_EXIT":
                payload = frame({"phase": local_phase})
            if phase == "RESTART":
                S.require(self.first_exited and self.replacement is None, BOUNDARY)
                boundary = state["worker_replacement"]
                S.require(type(server_ms) is int and server_ms == boundary["expiry_observed_at_db_ms"]
                          and server_ms >= boundary["original_lease_deadline_ms"]
                          and STAMP.fullmatch(boundary["customer_recorded_at"]) is not None, BOUNDARY)
                credentials = self.owner.program.passwords[self.owner.name]
                payload = frame({"phase": local_phase, "worker": credentials["wa_worker"],
                                 "issuer": credentials["wa_context_issuer"],
                                 "recorded_at": boundary["customer_recorded_at"],
                                 "expired_ms": boundary["original_lease_deadline_ms"]})
                S.require(len(payload) <= 256, BOUNDARY)
                self.replacement = open_replacement(self.owner)
                server_ms = None
            session = self.replacement or self.first
            record = session.advance(local_phase, payload, server_ms)
            pid = record["worker_pid"]
            if session is self.first:
                if phase == "INIT":
                    self.first_pid = pid
                S.require(pid == self.first_pid, BOUNDARY)
                if phase == "FIRST_EXIT" and record["status"] == "PASS":
                    S.require(self.first_exited, BOUNDARY)
                    state["worker_replacement"].update(first_worker_pid=pid, first_exit_code=self.first.process.poll())
            else:
                if phase == "RESTART":
                    S.require(pid != self.first_pid, BOUNDARY)
                    self.replacement_pid = pid
                    state["worker_replacement"]["replacement_worker_pid"] = pid
                S.require(pid == self.replacement_pid, BOUNDARY)
                if phase == "FINISH" and record["status"] == "PASS":
                    S.require(self.closed, BOUNDARY)
                    state["worker_replacement"]["replacement_exit_code"] = session.process.poll()
            self.index += 1
            return record

        def terminate_unconfirmed(self):
            return (self.replacement or self.first).terminate_unconfirmed()

    return Sessions
