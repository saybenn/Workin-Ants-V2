// Proposed scheduling conformance cases. This fixture models expected state changes in memory.
import assert from "node:assert/strict";
import test from "node:test";

const handler = "assignDefaultFreeTrack.v1";
const owner = "customer_buyer_profile";
const scopePrefix = "RuntimeWorkItem/synthetic-stable-work";
const allowedFields = Object.freeze([
  scopePrefix + "/EXECUTE/@row",
  scopePrefix + "/RESULT/pendingFence",
  scopePrefix + "/RESULT/workId",
  scopePrefix + "/intent/synthetic-original-intent",
  scopePrefix + "/revision/0",
  scopePrefix + "/sourceToken/synthetic-customer-source-r0-g0",
]);
const approved = Object.freeze({
  principal: "customer-default-free-recovery-scheduler.v1",
  login: "wa_app_runtime",
  actionOwner: "platform_integration_owner",
  action: "runtime.schedule_committed_customer_default_free_work.v1",
  purpose: "work.schedule_committed_customer_default_free",
  targetKind: "RuntimeWorkItem",
  policyVersion: "fixture-role-policy-1",
  securityGeneration: 3,
  workId: "synthetic-stable-work",
  intentRef: "synthetic-original-intent",
  sourceToken: "synthetic-customer-source-r0-g0",
  fields: allowedFields,
});

const source = Object.freeze({
  committed: true,
  owner,
  handler,
  intentRef: approved.intentRef,
  workId: approved.workId,
  userId: "synthetic-original-user",
  profileId: "synthetic-original-profile",
  creationReceipt: "synthetic-original-creation-receipt",
  semanticKey: owner + "/synthetic-original-profile/default-free-enrollment/v1",
  fingerprint: "synthetic-original-customer-command-fingerprint",
  payloadHash: "synthetic-original-payload-hash",
  lifecycle: "active",
  creationRevision: 0,
  privacyGeneration: 0,
  sourceToken: approved.sourceToken,
});

const row = Object.freeze({
  id: source.workId,
  intentRef: source.intentRef,
  handler,
  semanticKey: source.semanticKey,
  state: "pending",
  fence: 0,
  attemptCount: 0,
  lease: null,
  effectReceiptId: null,
  nextAttemptAt: null,
});

const canonicalResult = { status: "scheduled", value: { workId: row.id, pendingFence: 0 } };
const replayResult = { status: "already_scheduled", value: canonicalResult.value };
const unavailable = { status: "unavailable", retryable: true };
const denied = { status: "denied" };

function scenario(options = {}) {
  return {
    originalSessionActive: false,
    authority: { revoked: false, securityGeneration: 3, policyVersion: "fixture-role-policy-1" },
    intent: { ...source },
    work: [],
    // Sentinels for owner rows scheduling must preserve.
    business: { customerCreation: source.creationReceipt, enrollment: [], effect: [], inbox: [], completion: [] },
    ...options,
  };
}

function begin(state, grant = approved) {
  return { grant: { ...grant, fields: [...grant.fields] }, observedExisting: state.work.find(({ id }) => id === row.id) };
}

function commit(state, { grant }) {
  const isExactGrant = Object.entries(approved)
    .filter(([key]) => key !== "fields")
    .every(([key, expected]) => grant[key] === expected)
    && grant.fields.length === allowedFields.length
    && allowedFields.every((field, index) => grant.fields[index] === field);
  const isCurrent = grant.securityGeneration === state.authority.securityGeneration
    && grant.policyVersion === state.authority.policyVersion && !state.authority.revoked;
  if (!isExactGrant || !isCurrent) return denied;

  const isOriginal = Object.entries(source).every(([key, expected]) => state.intent[key] === expected);
  if (!isOriginal) return denied;

  // Model the write's uniqueness/recheck outcome after any earlier reader observed absence.
  const existing = state.work.find((work) => work.id === row.id || work.semanticKey === row.semanticKey
    || (work.intentRef === row.intentRef && work.handler === row.handler));
  if (!existing) {
    state.work.push({ ...row });
    return canonicalResult;
  }
  const pendingIdentity = Object.entries(row)
    .filter(([key]) => key !== "nextAttemptAt")
    .every(([key, expected]) => existing[key] === expected);
  return pendingIdentity ? replayResult : unavailable;
}

function expectNoMutation(state, attempt, response) {
  const snapshot = structuredClone(state);
  assert.deepEqual(commit(state, attempt), response);
  assert.deepEqual(state, snapshot);
}

test("fresh service schedules after the original session ends; retry retains the full row", () => {
  const state = scenario();
  const previousBusiness = structuredClone(state.business);
  assert.equal(state.originalSessionActive, false);
  assert.deepEqual(commit(state, begin(state)), canonicalResult);
  assert.deepEqual(state.work, [row]);
  expectNoMutation(state, begin(state), replayResult);
  assert.deepEqual(state.intent, source);
  assert.deepEqual(state.business, previousBusiness);
});

for (const winnerIndex of [0, 1]) {
  test("two attempts observed absence; attempt " + winnerIndex + " commits first", () => {
    const state = scenario();
    const [first, second] = [begin(state), begin(state)];
    assert.equal(first.observedExisting, undefined);
    assert.equal(second.observedExisting, undefined);
    const [winner, retry] = winnerIndex === 0 ? [first, second] : [second, first];
    assert.deepEqual(commit(state, winner), canonicalResult);
    expectNoMutation(state, retry, replayResult);
    assert.deepEqual(state.work, [row]);
  });
}

test("a lost scheduling response can be retried with fresh authority for the exact scope", () => {
  const state = scenario();
  commit(state, begin(state));
  const replacement = begin(state, { ...approved });
  expectNoMutation(state, replacement, replayResult);
  assert.deepEqual(state.work, [row]);
});

for (const [label, change] of Object.entries({
  "competing claim": { state: "leased", fence: 1, attemptCount: 1, lease: "synthetic-lease" },
  "existing different ID for same intent and handler": { id: "synthetic-app-winner" },
  "existing different intent for same semantic key": { intentRef: "synthetic-other-intent" },
  "existing different semantic key for the same primary ID": { semanticKey: "synthetic-other-key" },
  "already completed": { state: "completed", fence: 1, effectReceiptId: "synthetic-original-effect" },
})) {
  test(label + " returns retryable unavailable with no replacement", () => {
    const state = scenario();
    const attempt = begin(state);
    state.work.push({ ...row, ...change });
    expectNoMutation(state, attempt, unavailable);
  });
}

test("existing deferred retry time survives a matching pending replay", () => {
  const state = scenario({ work: [{ ...row, nextAttemptAt: "2026-12-09T00:00:00Z" }] });
  expectNoMutation(state, begin(state), replayResult);
});

for (const [field, value] of Object.entries({
  principal: "platform-default-free-recovery.v1",
  login: "wa_worker",
  actionOwner: "track_subscription_entitlement",
  action: "runtime.schedule_work.v1",
  purpose: "work.schedule",
  targetKind: "CustomerProfile",
  workId: "synthetic-foreign-work",
  intentRef: "synthetic-foreign-intent",
  sourceToken: "synthetic-stale-source-token",
  fields: [...allowedFields, scopePrefix + "/RESULT/leaseTokenHash"],
})) {
  test("denies a mismatched " + field, () => {
    const state = scenario();
    expectNoMutation(state, begin(state, { ...approved, [field]: value }), denied);
  });
}

for (const [label, update] of Object.entries({
  "advanced service generation": { securityGeneration: 4 },
  "revoked service": { revoked: true },
  "superseded Role policy": { policyVersion: "fixture-role-policy-2" },
})) {
  test("denies " + label + " between issue and action", () => {
    const state = scenario();
    const attempt = begin(state);
    Object.assign(state.authority, update);
    expectNoMutation(state, attempt, denied);
  });
}

for (const [field, value] of Object.entries({
  committed: false,
  owner: "track_subscription_entitlement",
  handler: "customer.lifecycle_changed.v1",
  workId: "synthetic-different-owner-work",
  userId: "synthetic-foreign-user",
  creationReceipt: "synthetic-different-creation-receipt",
  semanticKey: "synthetic-changed-semantic-key",
  fingerprint: "synthetic-changed-fingerprint",
  payloadHash: "synthetic-changed-payload",
  lifecycle: "archived",
  creationRevision: 1,
  privacyGeneration: 1,
  sourceToken: "synthetic-new-source-token",
})) {
  test("denies changed source " + field, () => {
    const state = scenario();
    const attempt = begin(state);
    state.intent[field] = value;
    expectNoMutation(state, attempt, denied);
  });
}
