// Offline decision fixture. Transaction identifiers, clock, and verified digests are synthetic.
import { deepStrictEqual } from "node:assert/strict";

const role = "wa_worker";
const principal = "platform-default-free-recovery.v1";
const owner = "track_subscription_entitlement";
const action = "track.read_customer_default_free_outcome.v1";
const purpose = "default_free_enrollment_recovery";
const enrollment = "assignDefaultFreeTrack.v1";
const resultFields = ["outcome", "selectionRevision", "receipt"];
const sourceOwner = "customer_buyer_profile";
const schema = "urn:workinants:database-review:foundation-payloads:v1#/$defs/assignDefaultFreeTrackCustomerResult";
const intentSchema = "urn:workinants:database-review:foundation-payloads:v1#/$defs/assignDefaultFreeTrackCustomerCommand";

const id = (n) => "00000000-0000-4000-8000-" + String(n).padStart(12, "0");
const fingerprint = "a".repeat(64);
const resultDigest = "b".repeat(64);
const semanticKey = sourceOwner + "/" + id(3) + "/default-free-enrollment/v1";
const original = { outcome: "enrolled", selectionRevision: "0", receipt: id(8) };

function precompletionFixture() {
  return {
    databaseClock: 15,
    oldLeaseDeadline: 20,
    currentAuthority: { securityGeneration: 11, policyVersion: "r1", revoked: false, disclosureProofRequired: false },
    target: {
      workId: id(1), intentRef: id(2), commandReceiptId: id(5),
      semanticKey, fingerprint, completedFence: 2,
    },
    scope: {
      role, principal, owner, action, purpose, targetKind: "RuntimeWorkItem",
      securityGeneration: 11, policyVersion: "r1", issuedAt: 26, expiresAt: 40,
      target: {
        workId: id(1), intentRef: id(2), commandReceiptId: id(5),
        semanticKey, fingerprint, completedFence: 2,
      },
      fields: [...resultFields], pid: 801, xid: "803",
    },
    reader: { pid: 801, xid: "803" },
    issuer: { login: "wa_context_issuer", pid: 800, xid: "802" },
    completion: { pid: 700, xid: "701" },
    business: {
      work: {
        id: id(1), intentRef: id(2), handler: enrollment, semanticKey, fence: 2,
        state: "leased", effectId: id(6), mutationXid: "699",
      },
      source: { profileId: id(3), userId: id(4), revision: "0", privacy: "0", lifecycle: "active", creationReceipt: id(9) },
      creation: { id: id(9), state: "committed", sameTransaction: true },
      intent: {
        id: id(2), sourceOwner, kind: "command", name: enrollment, schema: intentSchema, version: "1",
        profileId: id(3), userId: id(4), track: "customer", creationReceipt: id(9), revision: "0", privacy: "0",
        fingerprint, semanticKey, committed: true, payloadHashVerified: true,
      },
      command: {
        id: id(5), owner, operation: enrollment, subjectScope: "CustomerProfile:" + id(3),
        semanticKey, fingerprint, state: "committed", revision: "0", schema,
        schemaVersion: "1", mutationXid: "698", resultDigest, resultDigestVerified: true, result: { ...original },
      },
      effect: {
        id: id(6), commandReceiptId: id(5), owner, operation: enrollment,
        subjectScope: "CustomerProfile:" + id(3), semanticKey, fingerprint, state: "committed",
        fence: 1, revision: "0", schema, resultDigest, mutationXid: "698",
      },
      inbox: { id: id(7), intentRef: id(2), effectId: id(6), consumer: owner, handler: enrollment, payloadHash: fingerprint, mutationXid: "698" },
      enrollmentReceipt: {
        id: id(8), profileId: id(3), userId: id(4), track: "customer", sourceOwner,
        creationRevision: "0", revision: "0", semanticKey, fingerprint, effectId: id(6), selectionId: id(10), resultCode: "enrolled", mutationXid: "698",
      },
      selection: { id: id(10), kind: "free", revision: "0" },
      durableCounts: { work: 1, enrollment: 1, completion: 0, command: 1, effect: 1, inbox: 1 },
    },
  };
}

function completeThenLoseResponse(fixture) {
  const { business, completion, databaseClock, oldLeaseDeadline } = fixture;
  if (business.work.state !== "leased" || databaseClock >= oldLeaseDeadline
      || business.work.effectId !== business.effect.id || business.effect.fence > business.work.fence
      || business.durableCounts.completion !== 0) throw Error("invalid completion fixture");

  business.work.state = "completed";
  business.work.mutationXid = completion.xid;
  business.durableCounts.completion += 1;
  completion.responseDelivered = false;

  // Advance a fixture clock only. Live evidence must measure real PostgreSQL expiry.
  fixture.databaseClock = 30;
  return fixture;
}

function exactObject(actual, expected) {
  return actual !== null && typeof actual === "object" && !Array.isArray(actual)
    && Object.keys(actual).length === Object.keys(expected).length
    && Object.entries(expected).every(([key, value]) => Object.hasOwn(actual, key) && actual[key] === value);
}

function modelTerminalRead(fixture) {
  const { databaseClock, currentAuthority, target, scope, reader, issuer, business } = fixture;
  const closed = { status: "unavailable" };
  const denied = { status: "denied" };
  if (scope.role !== role || scope.principal !== principal || scope.owner !== owner
      || scope.action !== action || scope.purpose !== purpose || scope.targetKind !== "RuntimeWorkItem"
      || scope.securityGeneration !== currentAuthority.securityGeneration
      || scope.policyVersion !== currentAuthority.policyVersion || currentAuthority.revoked
      || scope.issuedAt > databaseClock || scope.expiresAt <= databaseClock
      || scope.pid !== reader.pid || scope.xid !== reader.xid
      || issuer.login !== "wa_context_issuer" || issuer.pid === reader.pid || issuer.xid === reader.xid
      || scope.fields.length !== resultFields.length || scope.fields.some((value, i) => value !== resultFields[i])
      || !exactObject(scope.target, target)) return denied;

  const { work, source, creation, intent, command, effect, inbox, enrollmentReceipt } = business;
  if (!work || !source || work.id !== target.workId || work.intentRef !== target.intentRef
      || work.handler !== enrollment || work.semanticKey !== target.semanticKey || work.fence !== target.completedFence
      || source.lifecycle !== "active" || source.revision !== "0" || source.privacy !== "0") return closed;
  if (!creation || creation.id !== source.creationReceipt || creation.state !== "committed" || !creation.sameTransaction
      || !intent || intent.id !== target.intentRef || intent.sourceOwner !== sourceOwner
      || intent.kind !== "command" || intent.name !== enrollment || intent.schema !== intentSchema || intent.version !== "1"
      || intent.profileId !== source.profileId || intent.userId !== source.userId || intent.track !== "customer"
      || intent.creationReceipt !== source.creationReceipt || intent.revision !== source.revision || intent.privacy !== source.privacy
      || intent.semanticKey !== target.semanticKey || intent.fingerprint !== target.fingerprint
      || !intent.committed || !intent.payloadHashVerified) return closed;
  if (work.state !== "completed" || !work.mutationXid
      || !command || command.id !== target.commandReceiptId || command.state !== "committed"
      || command.owner !== owner || command.operation !== enrollment || command.subjectScope !== "CustomerProfile:" + source.profileId
      || command.semanticKey !== target.semanticKey || command.fingerprint !== target.fingerprint
      || command.revision !== source.revision || command.schema !== schema || command.schemaVersion !== "1"
      || !command.resultDigestVerified
      || !effect || effect.id !== work.effectId || effect.commandReceiptId !== command.id
      || effect.state !== "committed" || effect.owner !== owner || effect.operation !== enrollment
      || effect.subjectScope !== command.subjectScope || effect.semanticKey !== target.semanticKey
      || effect.fingerprint !== target.fingerprint || effect.revision !== source.revision
      || effect.fence <= 0 || effect.fence > work.fence || effect.schema !== schema || effect.resultDigest !== command.resultDigest
      || effect.mutationXid !== command.mutationXid
      || !inbox || inbox.intentRef !== intent.id || inbox.effectId !== effect.id || inbox.consumer !== owner
      || inbox.handler !== enrollment || inbox.payloadHash !== target.fingerprint || inbox.mutationXid !== effect.mutationXid
      || !enrollmentReceipt || enrollmentReceipt.effectId !== effect.id || enrollmentReceipt.profileId !== source.profileId
      || enrollmentReceipt.userId !== source.userId || enrollmentReceipt.track !== "customer"
      || enrollmentReceipt.sourceOwner !== sourceOwner || enrollmentReceipt.creationRevision !== source.revision
      || enrollmentReceipt.revision !== "0" || enrollmentReceipt.semanticKey !== target.semanticKey
      || enrollmentReceipt.fingerprint !== target.fingerprint || enrollmentReceipt.resultCode !== "enrolled"
      || enrollmentReceipt.mutationXid !== effect.mutationXid || !enrollmentReceipt.selectionId
      || !exactObject(command.result, { outcome: "enrolled", selectionRevision: "0", receipt: enrollmentReceipt.id })) return closed;
  if (currentAuthority.disclosureProofRequired && fixture.disclosureProofCommitted !== true) return closed;
  return { status: "committed_historical", value: { ...command.result } };
}

function checkReceiptModel() {
  const cases = [
    ["fresh recovery after completed response loss and former lease expiry", () => {}, "committed_historical"],
    ["historical result ignores a subsequent paid selection", f => {
      f.business.selection = { id: id(10), kind: "paid", revision: "1" };
    }, "committed_historical"],
    ["wrong login", f => { f.scope.role = "wa_app_runtime"; }, "denied"],
    ["wrong service principal", f => { f.scope.principal = "other"; }, "denied"],
    ["wrong owner", f => { f.scope.owner = "other"; }, "denied"],
    ["wrong action", f => { f.scope.action = "assignDefaultFreeTrack.v1"; }, "denied"],
    ["wrong purpose", f => { f.scope.purpose = "work.complete"; }, "denied"],
    ["wrong target kind", f => { f.scope.targetKind = "CustomerProfile"; }, "denied"],
    ["wrong target Work", f => { f.scope.target.workId = id(19); }, "denied"],
    ["wrong target intent", f => { f.scope.target.intentRef = id(19); }, "denied"],
    ["wrong target command", f => { f.scope.target.commandReceiptId = id(19); }, "denied"],
    ["wrong target semantic identity", f => { f.scope.target.semanticKey = "foreign"; }, "denied"],
    ["wrong target fingerprint", f => { f.scope.target.fingerprint = "c".repeat(64); }, "denied"],
    ["old fence", f => { f.scope.target.completedFence = 1; }, "denied"],
    ["old service generation", f => { f.currentAuthority.securityGeneration += 1; }, "denied"],
    ["revoked service", f => { f.currentAuthority.revoked = true; }, "denied"],
    ["old policy version", f => { f.currentAuthority.policyVersion = "r2"; }, "denied"],
    ["expired authority", f => { f.scope.expiresAt = f.databaseClock; }, "denied"],
    ["reused grant on a different transaction", f => { f.reader.xid = "804"; }, "denied"],
    ["issuer reused reader session", f => { f.issuer.pid = f.reader.pid; }, "denied"],
    ["extra disclosure field", f => { f.scope.fields.push("effectId"); }, "denied"],
    ["source archived", f => { f.business.source.lifecycle = "archived"; }, "unavailable"],
    ["source privacy generation changed", f => { f.business.source.privacy = "1"; }, "unavailable"],
    ["source revision changed", f => { f.business.source.revision = "1"; }, "unavailable"],
    ["absent Work", f => { delete f.business.work; }, "unavailable"],
    ["creation receipt lost its durable origin link", f => { f.business.creation.sameTransaction = false; }, "unavailable"],
    ["foreign Work", f => { f.business.work.id = id(20); }, "unavailable"],
    ["preterminal Work outside the terminal route", f => { f.business.work.state = "leased"; }, "unavailable"],
    ["terminal with missing effect", f => { delete f.business.effect; }, "unavailable"],
    ["effect fence greater than completed fence", f => { f.business.effect.fence = 3; }, "unavailable"],
    ["effect fingerprint mismatch", f => { f.business.effect.fingerprint = "c".repeat(64); }, "unavailable"],
    ["command schema mismatch", f => { f.business.command.schemaVersion = "2"; }, "unavailable"],
    ["digest verification failed", f => { f.business.command.resultDigestVerified = false; }, "unavailable"],
    ["effect digest mismatch", f => { f.business.effect.resultDigest = "c".repeat(64); }, "unavailable"],
    ["uncommitted source intent", f => { f.business.intent.committed = false; }, "unavailable"],
    ["source intent digest mismatch", f => { f.business.intent.payloadHashVerified = false; }, "unavailable"],
    ["matched effect but unrelated commit transaction", f => { f.business.effect.mutationXid = "778"; }, "unavailable"],
    ["inbox link mismatch", f => { f.business.inbox.intentRef = id(20); }, "unavailable"],
    ["wrong enrollment receipt", f => { f.business.enrollmentReceipt.id = id(20); }, "unavailable"],
    ["extra result body field", f => { f.business.command.result.profileId = id(3); }, "unavailable"],
    ["required disclosure proof unavailable", f => {
      f.currentAuthority.disclosureProofRequired = true;
    }, "unavailable"],
    ["required disclosure proof already committed", f => {
      f.currentAuthority.disclosureProofRequired = true;
      f.disclosureProofCommitted = true;
    }, "committed_historical"],
    ["retained Free outcome outside this route", f => {
      f.business.command.result.outcome = "already_enrolled";
      f.business.enrollmentReceipt.resultCode = "already_enrolled";
      f.business.selection.kind = "free";
    }, "unavailable"],
    ["retained paid outcome outside this route", f => {
      f.business.command.result.outcome = "already_enrolled";
      f.business.enrollmentReceipt.resultCode = "already_enrolled";
      f.business.selection.kind = "paid";
    }, "unavailable"],
  ];

  const results = [];
  for (const [name, change, expected] of cases) {
    const f = completeThenLoseResponse(precompletionFixture());
    change(f);
    const before = JSON.stringify(f.business);
    const actual = modelTerminalRead(f);
    const repeat = modelTerminalRead(f);
    deepStrictEqual(actual, repeat, name);
    if (actual.status !== expected || before !== JSON.stringify(f.business)) throw Error(name);
    if (expected === "committed_historical") {
      if (f.completion.responseDelivered || f.databaseClock <= f.oldLeaseDeadline || f.scope.issuedAt <= f.oldLeaseDeadline
          || !exactObject(actual.value, original)
          || f.reader.pid === f.completion.pid || f.reader.xid === f.completion.xid
          || f.business.work.mutationXid !== f.completion.xid
          || Object.values(f.business.durableCounts).some(count => count !== 1)) throw Error(name + " evidence");
    } else if (Object.keys(actual).length !== 1) {
      throw Error(name + " field leak");
    }
    results.push({ name, expected, actual: actual.status });
  }
  return { cases: results.length, outcomes: results, synthetic: true };
}

const result = checkReceiptModel();
console.log(JSON.stringify(result, null, 2));
