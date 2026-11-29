"""Render and verify the known-lease Track acknowledgment-loss test variant."""

from hashlib import sha256


ENTRY = "known-track-ack-child.mjs"
SCHEMA = "workinants.p0d-known-track-ack-node.v1"
DRIVER_CHILD = "07ca1f2eebbbf8694f403beaf09348548afb3bc60beb8fcec86241b2a5792521"
DRIVER_TEST = "ce101ea37ec5404590bdec4156e26c96c76abc1bc885d856d0863d43e3a474c6"
OUTCOMES = {"CUSTOMER": "created", "SCHEDULE": "scheduled", "CLAIM": "claimed",
            "ENROLL": "unconfirmed", "REPLAY": "replay"}
PHASES = ("INIT", *OUTCOMES, "FINISH")
FAULT = {"driver_commit_acknowledged": True, "application_received_commit_ack": False,
         "worker_pool_closed_before_return": True}


def replace_once(raw, replacements):
    for before, after in replacements:
        if raw.count(before) != 1:
            raise ValueError("TRACK_ACK_DERIVATION_CHANGED")
        raw = raw.replace(before, after)
    return raw


def child(raw):
    if sha256(raw).hexdigest() != DRIVER_CHILD:
        raise ValueError("TRACK_ACK_DERIVATION_CHANGED")
    start = raw.index(b"const sequence = [")
    stop = raw.index(b"\n];", start) + len(b"\n];")
    return replace_once(raw, (
        (raw[start:stop], b'''const sequence = [
  ["CUSTOMER", "primary", "app", "customer", "created"],
  ["SCHEDULE", "primary", "app", "schedule", "scheduled"],
  ["CLAIM", "primary", "worker", "claim", "claimed"],
  ["ENROLL", "primary", "worker", "track", "unconfirmed"],
  ["REPLAY", "primary", "worker", "track", "replay"],
];'''),
        (b'"workinants.p0d-known-track-node.v1"', f'"{SCHEMA}"'.encode()),
        (b"class LateAttachmentFault extends Error {}", b"""class LateAttachmentFault extends Error {}
class WithheldCommitAcknowledgment extends Error {}"""),
        (b"attachment: 0, injected: false, binds: 0,",
         b"attachment: 0, injected: false, binds: 0, withheldResult: null, quarantined: false,"),
        (b'''      try {
        const result = await raw.begin(level, (tx) => {''', b'''      let result;
      try {
        result = await raw.begin(level, (tx) => {'''),
        (b'''        audit[side].settled = "fulfilled";
        return result;
      } catch (error) {
        audit[side].settled = "rejected";
        driverFailure(audit, side, error);
        throw error;
      }
    },
    end: (options) => raw.end(options),
''', b'''      } catch (error) {
        audit[side].settled = "rejected";
        driverFailure(audit, side, error);
        throw error;
      }
      audit[side].settled = "fulfilled";
      if (side === "runtime" && audit.phase === "ENROLL") {
        // Fulfillment is the pinned driver's actual acknowledgment. Discard it only here.
        need(audit.runtime.terminal.join(",") === "commit" && result?.value?.status === "enrolled");
        audit.withheldResult = result.value.value;
        throw new WithheldCommitAcknowledgment();
      }
      return result;
    },
    async end(options) {
      await raw.end(options);
      if (side === "runtime" && audit.phase === "ENROLL" && options?.timeout === 0) audit.quarantined = true;
    },
'''),
        (b"    const value = result.value;\n    need(value && Object.keys(value).sort().join(\",\") === \"outcome,receipt,selectionRevision\"",
         b"    const value = phase === \"ENROLL\" ? audit.withheldResult : result.value;\n    need(value && Object.keys(value).sort().join(\",\") === \"outcome,receipt,selectionRevision\""),
        (b"    attachment_rows: audit.attachment, injected_after_attachment: audit.injected };",
         b'''    attachment_rows: audit.attachment, injected_after_attachment: audit.injected,
    ...(phase === "ENROLL" ? { withheld_ack: {
      driver_commit_acknowledged: true, application_received_commit_ack: false, worker_pool_closed_before_return: true,
    } } : {}) };'''),
        (b'''          context, spec, state, enrollment, due);
      } finally {''',
         b'''          context, spec, state, enrollment, due);
        if (phase === "ENROLL") {
          need(audit.quarantined && audit.withheldResult && result?.status === "unconfirmed"
            && Object.keys(result).join(",") === "status", "OUTCOME_UNCONFIRMED");
        }
      } finally {'''),
        (b"      const transaction = verifiedTransaction(audit);\n      let lease = null;",
         b'''      const transaction = verifiedTransaction(audit);
      if (phase === "ENROLL") state.enrollmentPids = [transaction.runtime.pid, transaction.issuer.pid];
      if (phase === "REPLAY") {
        need(!state.enrollmentPids.includes(transaction.runtime.pid)
          && !state.enrollmentPids.includes(transaction.issuer.pid), "TRANSACTION_UNCONFIRMED");
      }
      let lease = null;'''),
    ))


def test_child(raw):
    if sha256(raw).hexdigest() != DRIVER_TEST:
        raise ValueError("TRACK_ACK_TEST_DERIVATION_CHANGED")
    start = raw.index(b"const phases = [")
    stop = raw.index(b";\n", start) + 1
    assertions = raw.index(b"const pass = await stubSession();")
    return replace_once(raw[:assertions], (
        (b'"./known-track-child.mjs"', f'"./{ENTRY}"'.encode()),
        (raw[start:stop], b'const phases = ["INIT", "CUSTOMER", "SCHEDULE", "CLAIM", "ENROLL", "REPLAY", "FINISH"];'),
        (b"      async end() { ended = true; },", b'''      async end({ timeout }) {
        if (!issuer && phase === "ENROLL" && timeout === 0 && mode === "quarantine-unconfirmed") {
          throw new Error("synthetic end failure");
        }
        ended = true;
      },'''),
        (b'          options.debug(pid, "commit");',
         b'''          options.debug(pid, "commit");
          if (!issuer && phase === "ENROLL" && mode === "commit-ack-unconfirmed") {
            throw new Error("synthetic missing driver acknowledgment");
          }'''),
    )) + b'''const pass = await stubSession();
assert.equal(pass.code, 0, JSON.stringify(pass.outputs.at(-1)));
assert.deepEqual(pass.outputs.map((output) => output.phase), phases);
const byPhase = Object.fromEntries(pass.outputs.map((output) => [output.phase, output]));
assert.equal(byPhase.ENROLL.outcome, "unconfirmed");
assert.equal(byPhase.ENROLL.runtime.terminal, "commit");
assert.equal(byPhase.ENROLL.issuer.terminal, "commit");
assert.deepEqual(byPhase.ENROLL.track.withheld_ack, {
  driver_commit_acknowledged: true, application_received_commit_ack: false, worker_pool_closed_before_return: true,
});
assert.equal(byPhase.ENROLL.track.result_sha256, byPhase.REPLAY.track.result_sha256);
assert.equal(byPhase.ENROLL.track.attempt_insert_count, 1);
assert.equal(byPhase.REPLAY.track.attempt_insert_count, 0);
assert.notEqual(byPhase.ENROLL.runtime.pid, byPhase.REPLAY.runtime.pid);
assert.notEqual(byPhase.ENROLL.issuer.pid, byPhase.REPLAY.issuer.pid);
assert.equal(Object.keys(pass.committed).length, 5);
assert.equal(new Set(Object.values(pass.committed)).size, 5);
assert.equal(Object.values(pass.subjects).filter(({ enrollment }) => enrollment).length, 1);
assert.deepEqual(pass.scopes.map(({ count }) => count), [179, 25, 20, 358, 358]);
const emitted = JSON.stringify(pass.outputs);
for (const secret of [...Object.values(secrets), ...pass.protectedBindings]) assert(!emitted.includes(secret));
for (const mode of ["commit-ack-unconfirmed", "quarantine-unconfirmed"]) {
  const stopped = await stubSession(mode);
  assert.equal(stopped.code, 1);
  assert.equal(stopped.outputs.at(-1).phase, "ENROLL");
  assert.equal(stopped.outputs.at(-1).status, "STOPPED");
  assert.equal(stopped.outputs.at(-1).outcome_unconfirmed, true);
  assert(stopped.pools.every((pool) => pool.ended));
}
console.log("Compiled Track application commit acknowledgment controls passed on driver doubles");
'''


def fault_exact(proof):
    return (type(proof) is dict and proof.keys() == FAULT.keys()
            and all(proof[key] is value for key, value in FAULT.items()))


def bind_protocol(protocol):
    prior = protocol.phase_result
    protocol.SCHEMA = SCHEMA
    protocol.OUTCOMES = OUTCOMES
    protocol.PHASES = PHASES
    protocol.CLAIMS = {"CLAIM"}
    protocol.CLOCK_PHASES = protocol.CLAIMS
    protocol.LIVE_PHASES = {"ENROLL", "REPLAY"}
    protocol.TRACK_PHASES = protocol.LIVE_PHASES

    def phase_result(body, expected, server_ms):
        if expected == "ENROLL":
            proof = body["track"]
            protocol.need(type(proof) is dict and fault_exact(proof.get("withheld_ack")))
            body = {**body, "track": {key: value for key, value in proof.items() if key != "withheld_ack"}}
        prior(body, expected, server_ms)

    protocol.phase_result = phase_result


def bind_observer(observer):
    prior = observer.pair_expected
    observer.PHASES = ("UNBORN", "SEEDED", *PHASES)

    def pair_expected(scope, grants, full42, previous, phase, node, fixture, expected_grants, tables):
        graph = {name: expected_grants[name] for name in OUTCOMES}
        if phase == "ENROLL":
            observer.need(node["outcome"] == "unconfirmed"
                          and fault_exact(node["track"].get("withheld_ack")), "TRACK_RESULT")
            # The inherited check tests the durable enrollment. The persisted Node receipt
            # carries the separate application outcome of unconfirmed.
            node = {**node, "outcome": "enrolled"}
        prior(scope, grants, full42, previous, phase, node, fixture, graph, tables)

    observer.pair_expected = pair_expected
