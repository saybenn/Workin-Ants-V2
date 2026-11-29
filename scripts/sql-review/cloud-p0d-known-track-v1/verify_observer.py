"""Validate the native observations for the two fixed known Customer/Work paths."""

import hashlib
import json
import re

PHASES = (
    "UNBORN", "SEEDED", "INIT", "CUSTOMER", "SCHEDULE", "CLAIM", "ENROLL", "REPLAY",
    "FAULT_CUSTOMER", "FAULT_SCHEDULE", "FAULT_CLAIM", "LATE_FAILURE", "RETRY", "STALE", "FINISH",
)
CASES = ("primary", "rollback")
GRANT_TABLE = "platform.database_action_grant"
WORK_TABLE = "platform.runtime_work_item"
CUSTOMER_DELTA = {
    "app.customer_profiles": 1,
    "app.customer_profile_lifecycle_event": 1,
    "platform.runtime_command_receipt": 1,
    "platform.owner_mutation_evidence": 1,
    "platform.runtime_outbox_message": 2,
    GRANT_TABLE: 1,
}
ENROLL_DELTA = {
    "app.track_subscriptions": 1,
    "app.track_base_selection": 1,
    "app.track_subscription_events": 1,
    "app.track_entitlement_grants": 1,
    "app.track_enrollment_receipt": 1,
    "platform.runtime_command_receipt": 1,
    "platform.runtime_effect_receipt": 1,
    "platform.runtime_inbox_receipt": 1,
    "platform.owner_mutation_evidence": 3,
    "platform.runtime_attempt": 1,
    WORK_TABLE: 0,
    GRANT_TABLE: 1,
}
SEED_DELTA = {
    "app.users": 2,
    "app.user_security_profiles": 2,
    "platform_private.identity_service_authorization": 1,
    "platform_private.identity_service_receipt": 1,
    "app.track_plans": 1,
    "app.track_entitlement_definitions": 1,
    "app.track_plan_entitlements": 1,
}
DELTAS = {
    "SEEDED": SEED_DELTA,
    "INIT": {},
    "CUSTOMER": CUSTOMER_DELTA,
    "SCHEDULE": {WORK_TABLE: 1, GRANT_TABLE: 1},
    "CLAIM": {WORK_TABLE: 0, GRANT_TABLE: 1},
    "ENROLL": ENROLL_DELTA,
    "REPLAY": {GRANT_TABLE: 1},
    "FAULT_CUSTOMER": CUSTOMER_DELTA,
    "FAULT_SCHEDULE": {WORK_TABLE: 1, GRANT_TABLE: 1},
    "FAULT_CLAIM": {WORK_TABLE: 0, GRANT_TABLE: 1},
    "LATE_FAILURE": {GRANT_TABLE: 1},
    "RETRY": ENROLL_DELTA,
    "STALE": {GRANT_TABLE: 1},
    "FINISH": {},
}
CHANGES = {
    "CUSTOMER": ("primary", "customer"),
    "SCHEDULE": ("primary", "schedule"),
    "CLAIM": ("primary", "claim"),
    "ENROLL": ("primary", "enroll"),
    "FAULT_CUSTOMER": ("rollback", "customer"),
    "FAULT_SCHEDULE": ("rollback", "schedule"),
    "FAULT_CLAIM": ("rollback", "claim"),
    "RETRY": ("rollback", "enroll"),
}
TRACK_CASE = {
    "ENROLL": "primary", "REPLAY": "primary", "LATE_FAILURE": "rollback",
    "RETRY": "rollback", "STALE": "primary",
}
SEED_FIELDS = {"users_exact", "service_exact", "catalog_exact"}
GROUP_FIELDS = {"count", "distinct_xids", "xid", "rows_sha256", "coherent", "result_digest"}
WORK_FIELDS = {
    "id", "identity_exact", "state", "fence", "attempt", "deadline_ms", "lease_digest_sha256",
    "effect_id", "mutation_xid", "row_sha256", "identity_sha256", "without_attachment_sha256", "live",
}
GRANT_FIELDS = {
    "id", "issuer_service", "role", "owner", "action", "purpose", "target_kind", "target_id",
    "security_generation", "source_generation", "policy", "pid", "runtime_xid", "issuer_xid",
    "fields_sha256", "row_sha256", "principal", "metadata_exact",
}
GRANT_BINDINGS = {
    "role", "owner", "action", "purpose", "target_kind", "target_id", "principal", "fields_sha256",
}
EMPTY_HASH = hashlib.sha256(b"[]").hexdigest()
USERS = frozenset(("8136b2ae-cea6-5c8d-a04e-9bd70784c943", "0c0ba942-ce1f-5fd4-aa1f-466be695de97"))
SERVICE = "lease-revoke-worker.v1"
POLICY = "wa-p0d-known-track.v1"
SHA = re.compile(r"[0-9a-f]{64}")
UUID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")
XID = re.compile(r"[1-9][0-9]{0,19}")
RECORDED_AT = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{3}Z")


def need(ok, check):
    if not ok:
        raise ValueError(f"P0D_TRACK_{check}_UNCONFIRMED")


def exact(value, fields):
    return type(value) is dict and value.keys() == fields


def matches(value, expression):
    return type(value) is str and expression.fullmatch(value) is not None


def integer(value, low=0, high=8192):
    return type(value) is int and low <= value <= high


def timestamp(value):
    return integer(value, 10**12, 10**13 - 1)


def read_group(group, customer):
    fields = GROUP_FIELDS | ({"recorded_at"} if customer else set())
    need(exact(group, fields), "SCOPE_SHAPE")
    need(integer(group["count"]) and integer(group["distinct_xids"]) and type(group["coherent"]) is bool,
         "SCOPE_SHAPE")
    for field, expression in (("xid", XID), ("rows_sha256", SHA), ("result_digest", SHA)):
        need(group[field] is None or matches(group[field], expression), "SCOPE_SHAPE")
    if customer:
        need(group["recorded_at"] is None or matches(group["recorded_at"], RECORDED_AT), "SCOPE_SHAPE")


def read_work(work):
    if work is None:
        return
    need(exact(work, WORK_FIELDS) and matches(work["id"], UUID) and matches(work["mutation_xid"], XID),
         "SCOPE_SHAPE")
    need(work["state"] in ("pending", "leased", "completed", "retry_wait", "dead_letter", "unknown")
         and type(work["identity_exact"]) is bool and type(work["live"]) is bool
         and integer(work["fence"], high=2**63 - 1) and integer(work["attempt"], high=2**31 - 1), "SCOPE_SHAPE")
    need(work["deadline_ms"] is None or timestamp(work["deadline_ms"]), "SCOPE_SHAPE")
    need(work["lease_digest_sha256"] is None or matches(work["lease_digest_sha256"], SHA), "SCOPE_SHAPE")
    need(work["effect_id"] is None or matches(work["effect_id"], UUID), "SCOPE_SHAPE")
    need(all(matches(work[field], SHA) for field in
             ("row_sha256", "identity_sha256", "without_attachment_sha256")), "SCOPE_SHAPE")


def read_scope(scope):
    """Return only the fixed, bounded native JSON projection."""
    need(exact(scope, {"server_ms", "restricted_clients", "seed", "cases"})
         and timestamp(scope["server_ms"]) and integer(scope["restricted_clients"])
         and exact(scope["seed"], SEED_FIELDS) and all(type(value) is bool for value in scope["seed"].values())
         and exact(scope["cases"], set(CASES)), "SCOPE_SHAPE")
    for case in scope["cases"].values():
        need(exact(case, {"customer", "work", "track"}), "SCOPE_SHAPE")
        read_group(case["customer"], True)
        read_work(case["work"])
        read_group(case["track"], False)
    return scope


def read_grants(value):
    """Return the typed native grant facts and digests without any raw token hash."""
    need(exact(value, {"count", "distinct_hashes", "grants"})
         and integer(value["count"], high=32) and integer(value["distinct_hashes"], high=32)
         and type(value["grants"]) is list and len(value["grants"]) == value["count"], "GRANT_SHAPE")
    for grant in value["grants"]:
        need(exact(grant, GRANT_FIELDS) and matches(grant["id"], UUID) and matches(grant["target_id"], UUID)
             and matches(grant["runtime_xid"], XID) and matches(grant["issuer_xid"], XID)
             and matches(grant["fields_sha256"], SHA) and matches(grant["row_sha256"], SHA)
             and integer(grant["pid"], 1, 2**31 - 1)
             and integer(grant["security_generation"], high=2**63 - 1)
             and integer(grant["source_generation"], high=2**63 - 1)
             and type(grant["metadata_exact"]) is bool, "GRANT_SHAPE")
        need(grant["issuer_service"] == "wa_context_issuer" and grant["policy"] == POLICY
             and grant["role"] in ("wa_app_runtime", "wa_worker")
             and grant["owner"] in ("customer_buyer_profile", "platform_integration_owner", "track_subscription_entitlement")
             and grant["action"] in ("SH-004.v1", "runtime.schedule_work.v1", "runtime.claim_work.v1", "assignDefaultFreeTrack.v1")
             and grant["purpose"] in ("provision", "work.schedule", "work.claim", "default_free_enrollment")
             and grant["target_kind"] in ("CustomerProfile", "RuntimeWorkItem")
             and grant["principal"] in (None, SERVICE, *USERS), "GRANT_SHAPE")
    return value


def compare42(value, previous, phase, tables):
    need(len(tables) == len(set(tables)) == 42 and exact(value, set(tables)), "FULL42_SHAPE")
    for row in value.values():
        need(exact(row, {"count", "rows_sha256"}) and integer(row["count"])
             and matches(row["rows_sha256"], SHA)
             and (row["rows_sha256"] == EMPTY_HASH) is (row["count"] == 0), "FULL42_SHAPE")
    if phase == "UNBORN":
        need(previous is None and all(row["count"] == 0 for row in value.values()), "FULL42_DELTA")
        return
    need(previous is not None and DELTAS[phase].keys() <= value.keys(), "FULL42_DELTA")
    for key, row in value.items():
        before = previous[key]
        if key in DELTAS[phase]:
            need(row["count"] == before["count"] + DELTAS[phase][key]
                 and row["rows_sha256"] != before["rows_sha256"], "FULL42_DELTA")
        else:
            need(row == before, "FULL42_DELTA")


def compare_grants(current, prior, phase, node, expected):
    old = {row["id"]: row for row in prior["grants"]} if prior is not None else {}
    now = {row["id"]: row for row in current["grants"]}
    xids = {row[field] for row in now.values() for field in ("runtime_xid", "issuer_xid")}
    need(len(now) == current["count"] == current["distinct_hashes"] and len(xids) == 2 * len(now)
         and all(now.get(key) == row for key, row in old.items()), "GRANT_PERSISTENCE")
    new = now.keys() - old.keys()
    if phase not in expected:
        need(not new, "GRANT_DELTA")
        return
    need(len(new) == 1 and node is not None, "GRANT_DELTA")
    runtime, issuer = node["runtime"], node["issuer"]
    row = now[next(iter(new))]
    spec = expected[phase]
    need(exact(spec, GRANT_BINDINGS | {"generation"}) and all(row[key] == spec[key] for key in GRANT_BINDINGS)
         and row["security_generation"] == 0 and row["source_generation"] == spec["generation"]
         and row["id"] == issuer["grant_id"] and row["pid"] == runtime["pid"]
         and row["issuer_xid"] == issuer["xid"] and row["runtime_xid"] == runtime["xid"]
         and row["metadata_exact"] and issuer["terminal"] == "commit"
         and runtime["terminal"] == ("rollback" if phase == "LATE_FAILURE" else "commit")
         and runtime["pid"] != issuer["pid"], "GRANT_BINDING")


def empty_group(group):
    return group["count"] == group["distinct_xids"] == 0 and group["coherent"] is False \
        and all(group[field] is None for field in group.keys() - {"count", "coherent", "distinct_xids"})


def exact_group(group, count, xid):
    return group["count"] == count and group["distinct_xids"] == 1 and group["xid"] == xid \
        and group["coherent"] and matches(group["rows_sha256"], SHA) and matches(group["result_digest"], SHA)


def same_work(row, before):
    if row is None or before is None:
        return row is before
    return all(row[key] == before[key] for key in WORK_FIELDS - {"live"})


def compare_case(case, old, change, node, fixture, server_ms, prior_ms):
    row, before = case["work"], old["work"]
    if row is not None:
        expected_live = row["state"] == "leased" and row["deadline_ms"] is not None and server_ms < row["deadline_ms"]
        need(row["id"] == fixture["workId"] and row["identity_exact"]
             and row["live"] is expected_live, "WORK_IDENTITY")
        if before is not None and before["live"] is False:
            need(not row["live"] or change == "claim", "WORK_CLOCK")
    if change == "customer":
        need(empty_group(old["customer"]) and exact_group(case["customer"], 6, node["runtime"]["xid"])
             and matches(case["customer"]["recorded_at"], RECORDED_AT), "CUSTOMER_GROUP")
    else:
        need(case["customer"] == old["customer"], "CUSTOMER_PERSISTENCE")
    if change == "enroll":
        need(empty_group(old["track"]) and exact_group(case["track"], 12, node["runtime"]["xid"]), "TRACK_GROUP")
    else:
        need(case["track"] == old["track"], "TRACK_PERSISTENCE")

    if change == "schedule":
        need(before is None and row is not None and row["state"] == "pending"
             and row["fence"] == row["attempt"] == 0 and row["effect_id"] is None
             and row["deadline_ms"] is None and row["lease_digest_sha256"] is None
             and row["mutation_xid"] == node["runtime"]["xid"], "WORK_SCHEDULE")
    elif change == "claim":
        lease = node["lease"]
        need(before is not None and row is not None and before["state"] == "pending"
             and row["state"] == "leased" and row["fence"] == row["attempt"] == lease["fence"] == 1
             and row["identity_sha256"] == before["identity_sha256"] and row["effect_id"] is None
             and row["row_sha256"] != before["row_sha256"]
             and row["deadline_ms"] == lease["deadline_ms"]
             and row["lease_digest_sha256"] == lease["lease_digest_sha256"]
             and row["mutation_xid"] == node["runtime"]["xid"] and row["live"]
             and prior_ms < row["deadline_ms"], "WORK_CLAIM")
    elif change == "enroll":
        need(before is not None and row is not None and before["effect_id"] is None
             and row["effect_id"] == fixture["rows"]["effect"] and row["mutation_xid"] == node["runtime"]["xid"]
             and row["without_attachment_sha256"] == before["without_attachment_sha256"]
             and row["row_sha256"] != before["row_sha256"], "WORK_ATTACHMENT")
    else:
        need(same_work(row, before), "WORK_PERSISTENCE")


def verify_track_observation(scope, prior, phase, node, fixture):
    label = TRACK_CASE[phase]
    case, previous = scope["cases"][label], prior["cases"][label]
    target = fixture["cases"][label]
    work, before = case["work"], previous["work"]
    detail = node["track"]
    need(work is not None and before is not None and work["state"] == "leased"
         and work["deadline_ms"] == before["deadline_ms"] and work["fence"] == before["fence"] == 1
         and work["lease_digest_sha256"] == before["lease_digest_sha256"], "TRACK_LEASE")
    if phase == "STALE":
        need(not work["live"] and scope["server_ms"] >= work["deadline_ms"]
             and node["outcome"] == "unavailable" and work["effect_id"] == target["rows"]["effect"]
             and case["track"]["coherent"] and detail == {
                 "result_sha256": None, "live_work_at_ms": None, "live_work_rows": 0, "attempt_insert_count": 0,
                 "attachment_rows": 0, "injected_after_attachment": False,
             }, "TRACK_STALE")
        return
    observed_at = detail["live_work_at_ms"]
    need(timestamp(observed_at) and before["live"] and prior["server_ms"] <= observed_at <= scope["server_ms"]
         and observed_at < work["deadline_ms"] and detail["live_work_rows"] == 1
         and detail["attachment_rows"] == 1, "TRACK_LIVE")
    if phase == "LATE_FAILURE":
        need(node["outcome"] == "rolled_back" and empty_group(case["track"]) and work["effect_id"] is None
             and detail["result_sha256"] is None and detail["attempt_insert_count"] == 1
             and detail["injected_after_attachment"] is True, "TRACK_ROLLBACK")
        return
    result = json.dumps(["enrolled", "0", target["rows"]["enrollment"]], separators=(",", ":")).encode("ascii")
    need(node["outcome"] == ("replay" if phase == "REPLAY" else "enrolled")
         and case["track"]["coherent"] and work["effect_id"] == target["rows"]["effect"]
         and detail["result_sha256"] == hashlib.sha256(result).hexdigest()
         and detail["attempt_insert_count"] == (0 if phase == "REPLAY" else 1)
         and detail["injected_after_attachment"] is False, "TRACK_RESULT")


def pair_expected(scope, grants, full42, previous, phase, node, fixture, expected_grants, tables):
    """Bind exact native deltas and content to the independently validated Node receipt."""
    need(phase in PHASES and set(expected_grants) == set(PHASES[3:-1]), "PHASE")
    read_scope(scope)
    read_grants(grants)
    need(scope["restricted_clients"] == 0 and (previous is None) is (phase == "UNBORN"), "PHASE")
    prior = previous["scope"] if previous is not None else None
    compare42(full42, previous["full42"] if previous is not None else None, phase, tables)
    need(grants["count"] == full42[GRANT_TABLE]["count"]
         and all(value is (phase != "UNBORN") for value in scope["seed"].values()), "SEED_OR_GRANT_COUNT")
    if phase in {"UNBORN", "SEEDED"}:
        need(node is None, "PHASE")
    else:
        need(type(node) is dict and node.get("phase") == phase and node.get("pools_closed") is True, "PHASE")
    compare_grants(grants, previous["grants"] if previous is not None else None, phase, node, expected_grants)
    if prior is None:
        for case in scope["cases"].values():
            need(empty_group(case["customer"]) and empty_group(case["track"]) and case["work"] is None, "BASELINE")
        return
    need(prior["server_ms"] <= scope["server_ms"], "WORK_CLOCK")
    changed_case, change = CHANGES.get(phase, (None, None))
    for label in CASES:
        compare_case(scope["cases"][label], prior["cases"][label], change if changed_case == label else None,
                     node, fixture["cases"][label], scope["server_ms"], prior["server_ms"])
    if phase in TRACK_CASE:
        verify_track_observation(scope, prior, phase, node, fixture)
