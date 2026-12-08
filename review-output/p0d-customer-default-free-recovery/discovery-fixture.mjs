// Run with node discovery-fixture.mjs. This is a reference model with synthetic
// inputs. It opens no connections and implements no production authorization.
const scope = "customer_buyer_profile/assignDefaultFreeTrack.v1";
const principal = "platform-default-free-recovery.v1";
const approved = Object.freeze({
  principal,
  login: "wa_worker",
  owner: "platform_integration_owner",
  action: "runtime.discover_customer_default_free_work.v1",
  purpose: "work.discover_customer_default_free",
  targetKind: "CustomerDefaultFreeDispatchScope",
  target: scope,
  fields: "items.disposition,items.intentRef,items.sourceToken,items.workId,items.expectedFence,continuation",
  securityGeneration: 7,
  policyGeneration: 3,
  revoked: false,
});
const startTime = 100;
const workerState = () => ({ cursors: new Map(), nextCursor: 0 });
const start = (pageSize) => ({ scope, pageSize });
const candidate = (key, changes = {}) => ({
  key,
  committed: true,
  owner: "customer_buyer_profile",
  kind: "command",
  handler: "assignDefaultFreeTrack.v1",
  schema: "urn:workinants:database-review:foundation-payloads:v1#/$defs/assignDefaultFreeTrackCustomerCommand",
  schemaVersion: "1",
  track: "customer",
  effectiveAt: startTime,
  creationRevision: 0,
  privacyGeneration: 0,
  currentPrivacyGeneration: 0,
  originMatches: true,
  customerActive: true,
  work: null,
  ...changes,
});
const work = (key, state, changes = {}) => ({
  id: "work-" + key,
  state,
  nextAttemptAt: null,
  deadline: null,
  handler: "assignDefaultFreeTrack.v1",
  identityMatches: true,
  fence: state === "pending" ? "0" : "2",
  ...changes,
});
const inDispatch = (row) => row.owner === "customer_buyer_profile" && row.kind === "command"
  && row.handler === "assignDefaultFreeTrack.v1";

function project(row, cutoff) {
  if (!row.committed || !row.customerActive || !row.originMatches
      || row.schema !== "urn:workinants:database-review:foundation-payloads:v1#/$defs/assignDefaultFreeTrackCustomerCommand"
      || row.schemaVersion !== "1" || row.track !== "customer" || row.effectiveAt > cutoff
      || row.creationRevision !== 0 || row.privacyGeneration !== 0
      || row.currentPrivacyGeneration !== row.privacyGeneration) return null;

  const item = { intentRef: "intent-" + row.key, sourceToken: "source-token-" + row.key };
  if (row.work === null) return { disposition: "schedule", ...item };
  const current = row.work;
  if (!current.identityMatches || current.handler !== "assignDefaultFreeTrack.v1"
      || current.fence === "9223372036854775807"
      || (current.nextAttemptAt !== null && current.nextAttemptAt > cutoff)) return null;
  const claimable = current.state === "pending"
    || (current.state === "leased" && current.deadline !== null && current.deadline <= cutoff);
  return claimable
    ? { disposition: "claim", ...item, workId: current.id, expectedFence: current.fence }
    : null;
}

function discover(rows, request, authority, dbTime, state, current = approved) {
  const denied = { status: "denied" };
  const invalid = { status: "invalid" };
  if (Object.keys(authority).length !== Object.keys(approved).length || authority.revoked || current.revoked
      || Object.keys(approved).some((key) => authority[key] !== current[key])) return denied;
  if (Object.keys(request).some((key) => !["scope", "pageSize", "continuation"].includes(key))
      || request.scope !== scope || !Number.isInteger(request.pageSize)
      || request.pageSize < 1 || request.pageSize > 16) return invalid;

  const visible = rows.filter((row) => row.committed && inDispatch(row));
  const keys = visible.map((row) => row.key).sort((first, second) => first - second);
  const cursor = request.continuation === undefined
    ? { scope, principal, security: current.securityGeneration, policy: current.policyGeneration,
        last: 0, upper: keys.at(-1) ?? 0, cutoff: dbTime, expires: dbTime + 60 }
    : state.cursors.get(request.continuation);
  if (!cursor || cursor.scope !== request.scope || cursor.principal !== authority.principal
      || cursor.security !== authority.securityGeneration || cursor.policy !== authority.policyGeneration
      || cursor.expires <= dbTime) return invalid;

  const eligibleWindow = visible.filter((row) => row.key > cursor.last && row.key <= cursor.upper)
    .sort((first, second) => first.key - second.key);
  const items = [];
  let examined = 0;
  let last = cursor.last;
  for (const row of eligibleWindow.slice(0, 64)) {
    examined += 1;
    last = row.key;
    const item = project(row, cursor.cutoff);
    if (item) items.push(item);
    if (items.length === request.pageSize) break;
  }
  let continuation = null;
  if (last < cursor.upper && (examined === 64 || items.length === request.pageSize)) {
    continuation = "fixture-cursor-" + ++state.nextCursor;
    state.cursors.set(continuation, { ...cursor, last });
  }
  return { status: "ok", page: { items, continuation } };
}

let passes = 0;
function equal(label, actual, expected) {
  const serialized = JSON.stringify(actual);
  if (serialized !== JSON.stringify(expected)) {
    throw new Error(label + " expected " + JSON.stringify(expected) + " received " + serialized);
  }
  passes += 1;
}

const mixed = [
  candidate(1),
  candidate(2, { work: work(2, "pending") }),
  candidate(3, { work: work(3, "leased", { deadline: startTime }) }),
  candidate(4, { work: work(4, "pending", { nextAttemptAt: startTime + 1 }) }),
  candidate(5, { work: work(5, "leased", { deadline: startTime + 1 }) }),
  candidate(6, { work: work(6, "completed") }),
  candidate(7, { work: work(7, "dead_letter") }),
  candidate(8, { owner: "different_owner" }),
  candidate(9, { kind: "event" }),
  candidate(10, { handler: "other.v1" }),
  candidate(11, { schema: "unsupported" }),
  candidate(12, { track: "professional" }),
  candidate(13, { committed: false }),
  candidate(14, { customerActive: false }),
  candidate(15, { currentPrivacyGeneration: 1 }),
  candidate(16, { originMatches: false }),
  candidate(17, { work: work(17, "leased", { deadline: startTime - 1, nextAttemptAt: startTime + 1 }) }),
  candidate(18, { work: work(18, "pending", { identityMatches: false }) }),
  candidate(19, { creationRevision: 1 }),
  candidate(20, { effectiveAt: startTime + 1 }),
  candidate(21, { work: work(21, "leased", { deadline: startTime - 1, fence: "9007199254740994" }) }),
  candidate(22, { work: work(22, "leased", { deadline: startTime - 1, fence: "9223372036854775807" }) }),
  candidate(23, { work: work(23, "retry_wait") }),
  candidate(24, { work: work(24, "unknown") }),
  candidate(25, { work: work(25, "pending", { handler: "other.v1" }) }),
];
const snapshot = JSON.stringify(mixed);
const resumed = discover(mixed, start(16), approved, startTime, workerState());
equal("fresh worker gets exact four safe descriptors", resumed, { status: "ok", page: {
  items: [
    { disposition: "schedule", intentRef: "intent-1", sourceToken: "source-token-1" },
    { disposition: "claim", intentRef: "intent-2", sourceToken: "source-token-2", workId: "work-2", expectedFence: "0" },
    { disposition: "claim", intentRef: "intent-3", sourceToken: "source-token-3", workId: "work-3", expectedFence: "2" },
    { disposition: "claim", intentRef: "intent-21", sourceToken: "source-token-21", workId: "work-21", expectedFence: "9007199254740994" },
  ],
  continuation: null,
} });
equal("discovery leaves every source and work field equal", JSON.stringify(mixed), snapshot);

const pageRows = [
  candidate(2), candidate(4), candidate(5, { work: work(5, "pending", { nextAttemptAt: startTime + 1 }) }),
  candidate(6), candidate(8),
];
const pageState = workerState();
const first = discover(pageRows, start(1), approved, startTime, pageState);
equal("page size stops after the first result", first.page.items.map((item) => item.intentRef), ["intent-2"]);
equal("first page supplies an opaque handle", first.page.continuation, "fixture-cursor-1");
pageRows.push(candidate(1), candidate(9));
pageRows.find((row) => row.key === 4).customerActive = false;
const continued = discover(pageRows, { ...start(16), continuation: first.page.continuation }, approved, startTime + 1, pageState);
equal("continuation rechecks candidates and honors frozen key and time bounds",
  continued.page.items.map((item) => item.intentRef), ["intent-6", "intent-8"]);
equal("exhaustion returns no cursor", continued.page.continuation, null);
const next = discover(pageRows, start(16), approved, startTime + 1, pageState);
equal("new sweep catches earlier, later and newly due candidates",
  next.page.items.map((item) => item.intentRef), ["intent-1", "intent-2", "intent-5", "intent-6", "intent-8", "intent-9"]);

const sparseState = workerState();
const sparseRows = Array.from({ length: 64 }, (_, i) => candidate(i + 1, { customerActive: false }));
sparseRows.push(candidate(65));
const sparse = discover(sparseRows, start(16), approved, startTime, sparseState);
equal("empty first page stops at 64 examined keys and continues", sparse.page, { items: [], continuation: "fixture-cursor-1" });
const sparseNext = discover(sparseRows, { ...start(16), continuation: sparse.page.continuation }, approved, startTime, sparseState);
equal("cursor advances by last examined key", sparseNext.page.items.map((item) => item.intentRef), ["intent-65"]);
equal("empty sweep is exhausted", discover([], start(1), approved, startTime, workerState()).page, { items: [], continuation: null });
const many = Array.from({ length: 17 }, (_, i) => candidate(i + 1));
equal("maximum valid page returns 16", discover(many, start(16), approved, startTime, workerState()).page.items.length, 16);

const badRequests = [
  { ...start(1), workId: "work-2" }, { ...start(1), intentRef: "intent-2" },
  { ...start(1), scope: "other-module" }, start(17), start(0), start(1.5),
  { ...start(1), continuation: "tampered" },
];
for (const request of badRequests) {
  equal("bad request: " + JSON.stringify(request),
    discover(mixed, request, approved, startTime, pageState), { status: "invalid" });
}
equal("expired cursor", discover(pageRows, { ...start(1), continuation: first.page.continuation },
  approved, startTime + 60, pageState), { status: "invalid" });
const newerPolicy = { ...approved, policyGeneration: 4 };
equal("refreshed authority cannot reuse a cursor under old Role policy",
  discover(pageRows, { ...start(1), continuation: first.page.continuation }, newerPolicy, startTime + 1, pageState, newerPolicy),
  { status: "invalid" });
const badGrants = [
  { login: "wa_app_runtime" }, { principal: "different-worker.v1" }, { owner: "different-owner" },
  { userId: "untrusted-user" }, { targetKind: "RuntimeWorkItem" },
  { action: "runtime.claim_work.v1" }, { purpose: "work.claim" }, { target: "known-id" }, { fields: "*" },
  { securityGeneration: 6 }, { policyGeneration: 2 }, { revoked: true },
];
for (const fields of badGrants) {
  equal("bad grant: " + JSON.stringify(fields), discover(mixed, start(16), { ...approved, ...fields },
    startTime, workerState()), { status: "denied" });
}
equal("committed revocation defeats the previously approved grant",
  discover(mixed, start(16), approved, startTime, workerState(), { ...approved, revoked: true }), { status: "denied" });
equal("no authority disclosure for empty candidate set",
  discover([], start(16), { ...approved, revoked: true }, startTime, workerState()), { status: "denied" });
console.log("Discovery reference model passed " + passes + " assertions");
