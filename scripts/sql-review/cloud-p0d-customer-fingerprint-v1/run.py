"""Prepare or execute the exact scoped Customer prior-fingerprint conflict proof."""

import argparse
import hashlib
from pathlib import Path
import json
import os
import re
import signal
import stat
import sys
from types import ModuleType
import uuid

import r1

SCRIPT = Path(__file__).resolve().parent
HERE = "scripts/sql-review/cloud-p0d-customer-fingerprint-v1"
CUSTOMER = "scripts/sql-review/cloud-p0d-known-customer-v1"
EVIDENCE = "context/reconciliation/cloud-phase0-evidence/2026-11-27"
OWNER = f"{EVIDENCE}/owner-716a1162/acceptance.json"
OWNER_SHA = "e913b361e228f277e3a2af392d894ddd03ebfcd66a2e6df76cd0b53dd2e085b3"
CUSTOMER_PINS = {
    "prior.py": "004de86f46de7429a8d01a77ef0333517cefdb831a1c2731fe693779b0eceea7",
    "proof.py": "f78feed194c26fb84f87c71264b3c769d1c058a19393586030bf3ea23104e4ec",
    "run.py": "b3e77d990015d5643c0b17a1b79dba807664ae7e5d0be11e204a615b3b2bfd05",
}
ARCHIVES = {
    "app": ("app-2e59e073", "af7258881decbf7d78f1c413a4283f64d7b0235d48c3c7f2200f8b683a69f7cc",
            "workinants.cloud-app-source8-acceptance.v1", "ACCEPT_EXACT_SCOPED_APP_SQL_CRITERIA_AND_CLEANUP",
            "EXACT_APP_FINITE_TWO_WRITE_CRITERIA_AND_CLEANUP_VERIFIED", "archived_files_sha256", 41),
    "customer": ("customer-1ce88caf", "f5d1e9db08fb6d8651a9b064bed8aad958e5bad509cbc7900abadd1e950b9d59",
                 "workinants.cloud-p0d-known-customer-acceptance.v1", "ACCEPT_EXACT_DISPOSABLE_KNOWN_CUSTOMER_MAIN",
                 "EXACT_FINITE_KNOWN_CUSTOMER_MAIN_AND_OWNED_CLEANUP_VERIFIED", "file_sha256", 56),
}
AUTHORITY = ("AGENTS.md", "context/reconciliation/directives/cloud-phase0-standing-authority-2026-11-27.md",
             "context/reconciliation/cloud-phase0-execution.md")
FILES = ("run.py", "r1.py", "observe.sql", "README.md", "test_run.py")
MODE = "prior-fingerprint"
NODE_STAGE = "PRIOR_FINGERPRINT_CONFLICT"
STAGE = "P0D_CUSTOMER_FINGERPRINT"
POST = STAGE + "_AFTER"
STATE = STAGE + "_STATE_UNCONFIRMED"
INPUT = STAGE + "_INPUTS_CHANGED"
PARITY = STAGE + "_NATIVE_LEDGER_PARITY_UNCONFIRMED"
SCHEMA = "workinants.cloud-p0d-customer-fingerprint-operation.v1"
SOURCE_SCHEMA = "workinants.cloud-p0d-customer-fingerprint-source-review.v1"
LITERAL_SCHEMA = "workinants.cloud-p0d-customer-fingerprint-literal-review.v1"
SOURCE_SCOPES = ["exact_accepted_R1_sql_and_identity_source_effect_observers",
                 "committed_unchanged_compiled_known_customer_prior_fingerprint_mode",
                 "one_exact_restricted_read_conflict_and_separate_new_grant",
                 "same_source8_global_backend_native_full42_full8_parity"]
LITERAL_SCOPES = ["exact_fresh_managed_daemon_pinned_PostgreSQL_17_image_and_owned_absence",
                  "readback_current_committed_packet_source8_tools_and_separate_grant_issuer",
                  "bounded_same_target_R1_fixture_then_one_stdin_only_Node_conflict_mode",
                  "sticky_remote_uncertainty_and_exact_only_owned_cleanup"]
AUTHOR = "/root/track_owner"
EXECUTE = "--execute-reviewed-cloud-p0d-customer-fingerprint-v1"
DRAFT = "SOURCE_DRAFT_NOT_RUN"
REVIEWABLE = "HELD_PENDING_EXACT_CUSTOMER_PRIOR_FINGERPRINT_REVIEWS"
PASS = "PASS_FINITE_KNOWN_CUSTOMER_PRIOR_FINGERPRINT_CONFLICT_ONLY"
PHASES = ("unborn", "r1", "conflict")
PRIOR_FP = "c4fdd595f8bee058923d096f94b21b2a18f87bf64d2836fd162ba4be218fa446"
APP_FP = "7299619aea58ddc7969b1e92da224f65597c5fe70455bfdf3c7dbfffb3dce099"


def root_path(override, draft):
    if override is not None:
        if draft and override.is_absolute() and override.resolve(strict=True) == override:
            return override
    elif SCRIPT == SCRIPT.parents[2] / HERE:
        return SCRIPT.parents[2]
    raise ValueError(INPUT)


def read_pinned(path, digest):
    def identity(value):
        return (value.st_dev, value.st_ino, value.st_mode, value.st_uid, value.st_gid,
                value.st_nlink, value.st_size, value.st_mtime_ns, value.st_ctime_ns)

    before = path.lstat()
    if path.resolve(strict=True) != path or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise ValueError(INPUT)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        opened = os.fstat(stream.fileno())
        raw = stream.read(128 * 1024 + 1)
        closed = os.fstat(stream.fileno())
    if (not identity(before) == identity(opened) == identity(closed) == identity(path.lstat())
            or len(raw) != before.st_size or hashlib.sha256(raw).hexdigest() != digest):
        raise ValueError(INPUT)
    return raw


def load_customer(root):
    previous = {}
    identity = object()
    try:
        for leaf, digest in CUSTOMER_PINS.items():
            path = root / CUSTOMER / leaf
            module = ModuleType("_workinants_fingerprint_customer_" + path.stem)
            module.__file__ = str(path)
            if leaf != "run.py":
                previous[path.stem] = sys.modules.get(path.stem, identity)
                sys.modules[path.stem] = module
            exec(compile(read_pinned(path, digest), str(path), "exec", dont_inherit=True), module.__dict__)
    finally:
        for key, old in previous.items():
            if old is identity:
                del sys.modules[key]
            else:
                sys.modules[key] = old
    return module


def capture_history(root, packet, blobs, customer, S):
    summaries, archive, old_app = {}, {}, None
    for kind, (leaf, digest, schema, decision, closure_decision, map_key, count) in ARCHIVES.items():
        prefix = f"{EVIDENCE}/{leaf}"
        path = f"{prefix}/acceptance.json"
        raw = S.pinned(root, path, digest)
        accepted = S.unique_json(raw)
        files = accepted[map_key]
        closure_pin = accepted["independent_closure_sha256"]
        S.require(accepted["schema"] == schema and accepted["decision"] == decision and accepted["operator_exit_code"] == 0
                  and accepted["assertion_promotions"] == 0 and len(files) == count
                  and files["operation.json"] == accepted["packet_sha256"] and files["independent-closure.json"] == closure_pin, INPUT)
        all_raw = {f"{prefix}/{name}": S.pinned(root, f"{prefix}/{name}", pin) for name, pin in files.items()}
        archive.update(all_raw)
        critical = ("independent-closure.json", "operation-exit.json", "operation.json", "evidence/run-evidence.json")
        audit, exit_record, former, outer = (S.unique_json(all_raw[f"{prefix}/{name}"]) for name in critical)
        identity = {"commit": accepted["source_commit"], "tree": accepted["source_tree"]}
        cleanup = audit["cleanup_verified"]
        S.require(audit["decision"] == closure_decision and audit["operator_exit_code"] == exit_record["exit_code"] == 0
                  and audit["outer_status"] == exit_record["stdout_status"] == outer["status"] == "PASS_MACHINERY_SUBSET_ONLY"
                  and audit["packet_sha256"] == exit_record["packet_sha256"] == outer["approved_packet_sha256"] == files["operation.json"]
                  and exit_record["outer_evidence_sha256"] == files["evidence/run-evidence.json"]
                  and exit_record["evidence_complete"] is True and exit_record["method"] == "ACTUAL_OPERATING_PROCESS_EXIT"
                  and former["source"] == identity == {"commit": audit["source_commit"], "tree": audit["source_tree"]}
                  and former["target"] == audit["target"] and former["daemon"] == audit["daemon"] == packet["daemon"]
                  and former["image"] == audit["image"] == packet["image"] and former["tools"]["sha256"] == packet["tools"]["sha256"]
                  and accepted["run_id"] == audit["run_id"] == exit_record["run_id"] == former["run_id"] == outer["run_id"] != packet["run_id"]
                  and all(former["target"][key] != packet["target"][key] for key in ("container_name", "volume_name"))
                  and former["posture"] == packet["posture"] == "D" and set(former["source8"]) == set(packet["source8"])
                  and all(value == packet["source8"][name] for name, value in former["source8"].items()
                          if not name.endswith("/history-manifest.json")), INPUT)
        if kind == "app":
            child_name = "evidence/app-source8/app-write-two-results.json"
            actual = S.unique_json(all_raw[f"{prefix}/{child_name}"])
            results = [value for value in actual["results"] if value["case"] == r1.NAME]
            S.require(accepted["Posture"] == actual["database_posture"] == "D" and type(cleanup) is dict and len(cleanup) == 9
                      and all(value is True for value in cleanup.values()) and audit["app_controls"]["R1_real_same_xid_source_effect_group"] is True
                      and actual["status"] == "PASS_FINITE_TWO_APP_WRITE_CRITERIA_ONLY" and len(results) == 1
                      and results[0]["complete_record_sequence_match"] is True and results[0]["operation_closed_before_observers"] is True
                      and results[0]["tables_observed"] == 42 and results[0]["all_other_tables_unchanged"] is True
                      and actual["fixture_owner_bypass_restored"] is True and actual["source_packet_unchanged_after"] is True
                      and audit["file_sha256"][child_name] == files[child_name], INPUT)
            old_app = former
            critical = (*critical, child_name)
        else:
            S.require(cleanup is True and accepted["posture"] == "D" and accepted["integrated_runtime_qualified"] is False
                      and accepted["known_customer"]["status"] == customer.PASS
                      and exit_record["node_status"] == customer.PASS and exit_record["first_reported_failure"] is None
                      and accepted["scope"]["prior_fingerprint"] == "HELD_SEPARATE_TARGET"
                      and former["known_customer"]["runtime_files"] == packet["known_customer"]["runtime_files"], INPUT)
        customer.add(blobs, path, raw, S)
        for name in critical:
            customer.add(blobs, f"{prefix}/{name}", all_raw[f"{prefix}/{name}"], S)
        summaries[kind] = {"acceptance_sha256": digest, "run_id": former["run_id"], "source": identity,
                           "artifact_map_sha256": S.aggregate(files), "verified_artifacts": count, "cleanup_sha256": closure_pin}
    return summaries, archive, old_app


def fixture_binding(customer, blobs, S):
    from pglast import parse_sql

    fixture = S.unique_json(blobs[f"{customer.PROOF}/fixture.json"])
    sql_packet = S.unique_json(blobs[f"{r1.FIXTURE}/fixtures.json"])
    r1_grant = sql_packet["grants"][r1.NAME]
    old = fixture["priorFingerprint"]
    primary = fixture["cases"]["primary"]
    ids, source = sql_packet["ids"], sql_packet["source_customer"]
    key = primary["request"]["semanticKey"]
    fields = S.sha("\n".join(r1_grant["allowed_fields"]).encode())
    sql = blobs[f"{r1.FIXTURE}/{r1.NAME}.sql"].decode()
    statements = [item.stmt for item in parse_sql(sql)]
    kinds = [type(statement).__name__ for statement in statements]
    inserts = [(statement.relation.schemaname, statement.relation.relname) for statement in statements if type(statement).__name__ == "InsertStmt"]
    expected_inserts = [("platform", "runtime_command_receipt"), ("app", "customer_profiles"),
                        ("app", "customer_profile_lifecycle_event"), ("platform", "owner_mutation_evidence"),
                        ("platform", "runtime_outbox_message"), ("platform", "runtime_outbox_message")]
    nested = statements[7].withClause.ctes if len(statements) == 11 and kinds[7] == "SelectStmt" and statements[7].withClause else ()
    S.require(kinds == ["SelectStmt", *["InsertStmt"] * 6, "SelectStmt", "ConstraintsSetStmt", "SelectStmt", "TransactionStmt"]
              and inserts == expected_inserts and len(nested) == 1 and type(nested[0].ctequery).__name__ == "InsertStmt"
              and nested[0].ctequery.relation.schemaname == "platform" and nested[0].ctequery.relation.relname == "runtime_effect_receipt"
              and statements[-1].kind.name == "TRANS_STMT_COMMIT", INPUT)
    observer_kinds = [type(item.stmt).__name__ for item in parse_sql(blobs[f"{HERE}/observe.sql"].decode())]
    S.require(observer_kinds == ["TransactionStmt", "VariableSetStmt", "SelectStmt", "TransactionStmt"], INPUT)
    S.require(old["state"] == "HELD_SEPARATE_TARGET" and old["priorFingerprint"] == PRIOR_FP
              and primary["fingerprint"] == APP_FP != PRIOR_FP and sql.count(PRIOR_FP) == 3 and APP_FP not in sql
              and source["fixture_values"]["response"]["value"]["receipt"]["fingerprint"] == PRIOR_FP
              and source["semantic_key"] == key and old["observations"]["source"] == source["observer_expected"]
              and primary["target"]["receiptId"] == ids["RuntimeCommandReceipt"]
              and primary["target"]["customerProfileId"] == ids["CustomerProfile"] == r1_grant["target_id"]
              and primary["target"]["userId"] == ids["user"] == r1_grant["principal_user_id"]
              and len(r1_grant["allowed_fields"]) == len(set(r1_grant["allowed_fields"])) == 208
              and len(primary["fields"]) == len(set(primary["fields"])) == 179
              and S.sha("\n".join(primary["fields"]).encode()) == primary["fieldsSha256"], INPUT)
    return {"stored_fingerprint": PRIOR_FP, "application_fingerprint": APP_FP, "semantic_key": key,
            "receipt_id": ids["RuntimeCommandReceipt"], "customer_id": ids["CustomerProfile"], "known_user": ids["user"],
            "r1_policy": r1_grant.get("policy_version", "ctx01-source-fixture.v1"), "node_policy": fixture["policyVersion"],
            "r1_allowed_fields_sha256": fields, "node_allowed_fields_sha256": primary["fieldsSha256"],
            "r1_fixture_sql_sha256": S.sha(sql.encode()), "observer_sha256": S.sha(blobs[f"{HERE}/observe.sql"]),
            "only_fixture_identity_trigger_toggles": True, "security_policy_changes": False}


def compose(root, tool, run_id, *, draft):
    customer = load_customer(root)
    old, smoke, renewal, modules = customer.compose(root, tool, run_id, OWNER, OWNER_SHA, draft=True)
    _, packet, blobs, inner, manifest, nested, files, archive = old
    S, P = modules[0].S, modules[0].P
    S.require(all(S.sha(blobs[f"{CUSTOMER}/{leaf}"]) == digest for leaf, digest in CUSTOMER_PINS.items()), INPUT)
    for name in AUTHORITY:
        customer.add(blobs, name, S.read(root / name, 512 * 1024), S)
    for leaf in FILES:
        customer.add(blobs, f"{HERE}/{leaf}", S.read(SCRIPT / leaf, 128 * 1024), S)
    history, prior_archive, accepted_app = capture_history(root, packet, blobs, customer, S)
    for name in (*r1.LIBRARIES, *r1.SUPPORT):
        digest = accepted_app["source_pins"][name]
        S.require(name not in r1.LIBRARIES or r1.LIBRARIES[name] == digest, INPUT)
        customer.add(blobs, name, S.pinned(root, name, digest), S)
    fixture = fixture_binding(customer, blobs, S)
    r1_module = r1.load(root, blobs, S)
    directory = P.SCRATCH / f"wa-cloud-p0d-customer-fingerprint-{run_id}"
    pins = {name: S.sha(raw) for name, raw in blobs.items()}
    source = None if draft else S.verify_committed(root, blobs)
    if source is not None:
        S.verify_committed(root, prior_archive, expected=source)
    packet["known_customer"].update(modes=[MODE], prior_fingerprint="SEPARATE_R1_TARGET_NOT_RUN")
    packet.update(schema=SCHEMA, status=DRAFT if draft else REVIEWABLE, source=source, source_pins=pins,
                  source_aggregate_sha256=S.aggregate(pins), nested_manifest=P.bind(directory / "run-manifest.json", nested),
                  archive=P.bind(directory / "source8.tar", archive), app_source8={"held_source_proof": accepted_app["app_source8"]["held_source_proof"]},
                  prior_fingerprint={"fixture": fixture, "prior_acceptances": history, "posture": "D", "step20_active": False,
                                     "assertion_promotions": 0, "changed_body_wire_qualified": False, "status": "NOT_RUN"})
    return (directory, packet, blobs, inner, manifest, nested, files, archive), (customer, smoke, renewal, modules, r1_module)


def prepare(root, tool, *, draft):
    prepared, context = compose(root, tool, str(uuid.uuid4()), draft=draft)
    directory, packet, _, _, _, nested, files, archive = prepared
    P, S = context[3][0].P, context[3][0].S
    directory.mkdir(mode=0o700)
    P.private_path(directory, file=False)
    P.write_new(directory / "run-manifest.json", nested)
    P.write_new(directory / "source8.tar", archive)
    P.write_source(directory / "source8", files)
    raw = S.encode(packet)
    P.write_new(directory / "operation.json", raw)
    return {"packet": str(directory / "operation.json"), "sha256": S.sha(raw), "sources": len(packet["source_pins"]),
            "runtime": "NOT_RUN", "state": packet["status"]}


def read_closed(root, path, *, draft):
    _, (basis, _, _) = load_customer(root).load_smoke(root).mechanism()
    S, P = basis.S, basis.P
    P.private_path(path.parent, file=False)
    raw = S.read(P.private_path(path, file=True))
    packet = S.unique_json(raw)
    S.require(packet["status"] == (DRAFT if draft else REVIEWABLE) and packet["schema"] == SCHEMA, INPUT)
    prepared, context = compose(root, Path(packet["tools"]["path"]), packet["run_id"], draft=draft)
    directory, expected, _, _, _, nested, files, archive = prepared
    S.require(raw == S.encode(expected) and path == directory / "operation.json", INPUT)
    context[3][1].compare_source8(directory, nested, files, archive)
    return prepared, context, raw


def bindings(packet, raw, plan, customer):
    case = packet["prior_fingerprint"]
    return {**customer.review_bindings(packet, raw, plan), "prior_operations": case["prior_acceptances"], "fixture": case["fixture"]}


def reviews(directory, packet, raw, context):
    customer, _, _, (basis, plan, _), _ = context
    detail = bindings(packet, raw, plan, customer)
    S, P = basis.S, basis.P
    source, source_pin = P.read_review(directory / "source-review.json", schema=SOURCE_SCHEMA, bindings=detail, scopes=SOURCE_SCOPES)
    actual = {**detail, "source_review_sha256": source_pin, "daemon": packet["daemon"], "image": packet["image"], "target": packet["target"]}
    literal, literal_pin = P.read_review(directory / "literal-review.json", schema=LITERAL_SCHEMA, bindings=actual, scopes=LITERAL_SCOPES)
    S.require(source["source_author"] == literal["source_author"] == AUTHOR
              and source["reviewer"] not in {"/root", AUTHOR} and literal["reviewer"] not in {"/root", AUTHOR}, INPUT)
    return {"source": source_pin, "literal": literal_pin, "source_reviewer": source["reviewer"], "literal_reviewer": literal["reviewer"]}


GRANT_TABLE = "platform.database_action_grant"
SCOPE_FIELDS = {"receipt", "group", "grant_rows", "distinct_grant_tokens", "restricted_clients"}
RECEIPT_FIELDS = {"id", "fingerprint", "state", "semantic_key", "result_digest", "mutation_xid",
                  "stored_fingerprint_exact", "stored_digest_exact"}
GRANT_FIELDS = {"id", "target_id", "target_kind", "role", "issuer", "owner", "action", "purpose", "principal",
                "service_principal_null", "pid", "xid", "issuer_xid", "policy", "security_generation", "source_generation",
                "field_count", "fields_sha256", "row_sha256", "metadata_exact"}
UUID4 = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}")
UUID_TEXT = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")
SAFE_LABEL = re.compile(r"[a-zA-Z0-9_./-]{1,160}")


def matches(value, pattern):
    return type(value) is str and pattern.fullmatch(value) is not None


def numbers(value, lo=0, hi=8192):
    return type(value) is int and lo <= value <= hi


def shape_scope(value, S, proof):
    S.require(type(value) is dict and set(value) == SCOPE_FIELDS and numbers(value["restricted_clients"])
              and numbers(value["distinct_grant_tokens"], hi=32) and type(value["grant_rows"]) is list
              and len(value["grant_rows"]) <= 32, STATE)
    group = value["group"]
    S.require(type(group) is dict and set(group) == {"total", "distinct_xids", "xid"}
              and numbers(group["total"]) and numbers(group["distinct_xids"])
              and (group["xid"] is None or matches(group["xid"], proof.XID)), STATE)
    row = value["receipt"]
    if row is not None:
        S.require(type(row) is dict and set(row) == RECEIPT_FIELDS and matches(row["id"], UUID_TEXT)
                  and all(matches(row[name], S.HASH) for name in ("fingerprint", "result_digest"))
                  and all(matches(row[name], SAFE_LABEL) for name in ("state", "semantic_key"))
                  and matches(row["mutation_xid"], proof.XID)
                  and all(type(row[name]) is bool for name in ("stored_fingerprint_exact", "stored_digest_exact")), STATE)
    for grant in value["grant_rows"]:
        S.require(type(grant) is dict and set(grant) == GRANT_FIELDS and matches(grant["id"], UUID4)
                  and all(matches(grant[name], UUID_TEXT) for name in ("principal", "target_id"))
                  and all(matches(grant[name], SAFE_LABEL) for name in ("target_kind", "role", "issuer", "owner", "action", "purpose", "policy"))
                  and all(matches(grant[name], S.HASH) for name in ("fields_sha256", "row_sha256"))
                  and all(matches(grant[name], proof.XID) for name in ("xid", "issuer_xid"))
                  and all(type(grant[name]) is bool for name in ("service_principal_null", "metadata_exact"))
                  and numbers(grant["pid"], 1, 2**31 - 1) and numbers(grant["field_count"])
                  and all(numbers(grant[name], hi=2**63 - 1) for name in ("security_generation", "source_generation")), STATE)
    return value


def expected_grant(grant, binding, *, old, S):
    prefix = "r1" if old else "node"
    expected = {"target_id": binding["customer_id"], "target_kind": "CustomerProfile", "role": "wa_app_runtime",
                "issuer": "wa_context_issuer", "owner": "customer_buyer_profile", "action": "SH-004.v1", "purpose": "provision",
                "principal": binding["known_user"], "service_principal_null": True, "policy": binding[prefix + "_policy"],
                "security_generation": 0, "source_generation": 0, "field_count": 208 if old else 179,
                "fields_sha256": binding[prefix + "_allowed_fields_sha256"], "metadata_exact": True}
    S.require(all(grant[name] == value for name, value in expected.items()), STATE)


def compare(phase, full, scope, previous, typed, binding, app_fixture, S):
    grants = scope["grant_rows"]
    count = PHASES.index(phase)
    by_id = {row["id"]: row for row in grants}
    all_xids = {row[name] for row in grants for name in ("xid", "issuer_xid")}
    S.require(scope["restricted_clients"] == 0 and len(by_id) == len(grants) == scope["distinct_grant_tokens"] == count
              and len(all_xids) == 2 * count and full[GRANT_TABLE]["count"] == count, STATE)
    if phase == "unborn":
        S.require(previous is None and typed is None and scope["receipt"] is None
                  and scope["group"] == {"total": 0, "distinct_xids": 0, "xid": None}
                  and all(table == {"count": 0, "rows_sha256": S.sha(b"[]")} for table in full.values()), STATE)
        return
    old_full, old_scope = previous
    receipt = scope["receipt"]
    S.require(receipt is not None and receipt["id"] == binding["receipt_id"] and receipt["fingerprint"] == binding["stored_fingerprint"]
              and receipt["semantic_key"] == binding["semantic_key"] and receipt["state"] == "committed"
              and receipt["stored_fingerprint_exact"] is receipt["stored_digest_exact"] is True
              and scope["group"] == {"total": 7, "distinct_xids": 1, "xid": receipt["mutation_xid"]}, STATE)
    if phase == "r1":
        expected = {**app_fixture["committed_expected_counts"], GRANT_TABLE: 1}
        S.require(typed is None and all(full[row]["count"] == wanted
                  and (full[row]["rows_sha256"] != old_full[row]["rows_sha256"]) is (wanted > 0)
                  for row, wanted in expected.items()) and grants[0]["xid"] == receipt["mutation_xid"], STATE)
        expected_grant(grants[0], binding, old=True, S=S)
        return
    first = old_scope["grant_rows"][0]
    S.require(scope["receipt"] == old_scope["receipt"] and scope["group"] == old_scope["group"]
              and by_id.get(first["id"]) == first and all(full[key] == old_full[key] for key in full if key != GRANT_TABLE)
              and full[GRANT_TABLE]["rows_sha256"] != old_full[GRANT_TABLE]["rows_sha256"], STATE)
    current = next(row for row in grants if row["id"] != first["id"])
    actual = typed["cases"]["conflict"]["tuple"]
    S.require(current["pid"] == actual["pid"] and current["xid"] == actual["xid"], STATE)
    expected_grant(current, binding, old=False, S=S)


def route_node_mode(customer):
    proof = customer.proof
    proof.MODES = (MODE,)
    proof.NODE_STAGES = {MODE: {NODE_STAGE}}
    proof.HARNESS_STEPS |= {NODE_STAGE}
    proof.CASE_EXPECTATIONS = {MODE: {"conflict": ("conflict", ("READ_ROW",))}}
    return proof


def owner_type(root, context):
    customer, smoke, renewal, modules, r1_module = context
    S, P = modules[0].S, modules[0].P
    proof = route_node_mode(customer)

    class Owner(customer.owner_type(root, smoke, renewal, modules)):
        def configure_program(self):
            super().configure_program()
            self.report["schema"] = "workinants.cloud-p0d-customer-fingerprint-run-evidence.v1"
            self.report["known_customer"].update(prior_fingerprint=self.operation["prior_fingerprint"], bounded_conflict_observed=False)
            p = self.program
            p.SAFE_FAILURE_CODES |= {STATE, INPUT, PARITY, r1.CODE}
            stages = {STAGE, STAGE + "_R1_SETUP", STAGE + "_NODE", f"NATIVE_{POST}", f"LEDGER_{POST}", "LEDGER_FINGERPRINT_customer-fingerprint-after"}
            stages |= {f"{STAGE}_{phase.upper()}" for phase in PHASES}
            p.SAFE_FAILURE_STAGES |= stages | {name + "_CLOSED" for name in stages}

        def read_source(self, name):
            return S.read(root / name)

        def observe_fingerprint(self, phase, table_fixture, expected_scope, previous=None, typed=None):
            p = self.program
            stage = f"{STAGE}_{phase.upper()}"
            self.set_stage(stage)
            with self.closed_boundary(stage):
                full = self.closed_record(f"{r1.FIXTURE}/complete-state-observe.sql")
                scope = self.closed_record(f"{HERE}/observe.sql")
                source, effect, identity = (None, None, None) if phase == "unborn" else tuple(
                    self.closed_record(f"{r1.FIXTURE}/{leaf}") for leaf in
                    ("source-customer-observe.sql", "effect-coherence-observe.sql", "user-coherence-observe.sql"))
            readback = {key + "_sha256": S.sha(S.encode(value)) for key, value in
                        (("full42", full), ("scope", scope), ("source", source), ("effect", effect), ("identity", identity))}
            try:
                proof.check_full42_shape(full, table_fixture["setup_expected_counts"], S)
                readback["full42"] = full
            except S.Held:
                pass
            try:
                readback["scope"] = shape_scope(scope, S, proof)
            except S.Held:
                pass
            for key, value in (("source", source), ("effect", effect), ("identity", identity)):
                if (type(value) is dict and set(value) == set(expected_scope[key])
                        and all(type(value[name]) is type(expected) for name, expected in expected_scope[key].items())):
                    readback[key] = value
            state = self.report["known_customer"]["checkpoints"]
            state[phase] = {"status": "OBSERVED_PENDING_COMPARISON", "readback": p.write_safe(f"customer-fingerprint-{phase}-readback.json", readback)}
            p.save()
            S.require({"full42", "scope"} <= readback.keys(), STATE)
            if phase != "unborn":
                S.require({key: readback.get(key) for key in expected_scope} == expected_scope, STATE)
            compare(phase, full, scope, previous, typed, self.operation["prior_fingerprint"]["fixture"], table_fixture, S)
            state[phase]["status"] = "PASS"
            p.save()
            return full, scope

        def prepare_r1(self, native):
            p = self.program
            self.set_stage(STAGE + "_R1_SETUP")
            path = p.OUT / "fingerprint-r1"
            with self.closed_boundary(STAGE + "_R1_SETUP"):
                receipt = r1.run(r1_module, self, native, path, S)
                evidence_file = path / "app-write-two-results.json"
                raw, origin = p.closed_bytes(P.private_path(evidence_file, file=True))
                S.require(S.unique_json(raw) == receipt, r1.CODE)
                p.STATE["origins"][evidence_file.relative_to(p.OUT).as_posix()] = origin
                state = self.report["known_customer"]
                state["r1_setup"] = {"status": receipt["status"], "sha256": S.sha(raw), "path": evidence_file.relative_to(p.OUT).as_posix()}
                p.save()
                expected = {"schema": r1.SCHEMA, "run_id": self.operation["run_id"], "container_id": self.resources.cid,
                            "volume_created_at": self.resources.volume_birth, "source_commit": self.operation["source"]["commit"],
                            "source_tree": self.operation["source"]["tree"], "packet_sha256": S.sha(self.raw),
                            "reviewed_packet_sha256": self.operation["source_pins"][f"{r1.FIXTURE}/fixtures.json"],
                            "status": r1.PASS, "evidence_complete": True, "fixture_owner_bypass_restored": True,
                            "source_packet_unchanged_after": True, "unexpected": [], "database_posture": "D"}
                S.require(all(receipt[key] == value for key, value in expected.items()) and not self.transport.unknown, r1.CODE)
                results = receipt["results"]
                S.require(len(results) == 1 and results[0]["case"] == r1.NAME and results[0]["grants_retained"] == 1
                          and results[0]["operation_closed_before_observers"] is True and results[0]["tables_observed"] == 42
                          and results[0]["complete_record_sequence_match"] is True and results[0]["all_other_tables_unchanged"] is True
                          and receipt["sanitization"] == {"context_secrets_or_hashes_found": False,
                              "raw_errors_handles_statement_bodies_or_row_values_retained": False}, r1.CODE)

        def invoke_conflict(self):
            p, cid = self.program, self.resources.cid
            stage = STAGE + "_NODE"
            self.set_stage(stage)
            state = self.report["known_customer"]["modes"][MODE]
            target = self.observed_target()
            S.require(not self.transport.unknown and target["container_id"] == cid and target["network"] == "none"
                      and target["published_ports"] is False, customer.ENTRY)
            state["runtime_readback"] = self.check_runtime_sources()
            passwords = p.passwords[self.name]
            app, issuer = passwords["wa_app_runtime"], passwords["wa_context_issuer"]
            S.require(matches(app, S.HASH) and matches(issuer, S.HASH) and app != issuer, customer.ENTRY)
            credentials = json.dumps({"app": app, "issuer": issuer}, separators=(",", ":")).encode()
            state["status"] = "DISPATCH_PENDING"
            p.save()
            with self.closed_boundary(stage):
                try:
                    reply = self.exact_container_exec("-i", "--user", "65534:65534", cid, "/usr/bin/env", "-i", smoke.NODE,
                                                      f"{customer.REMOTE}/{customer.NODE_MAIN}", MODE, smoke.DRIVER, input=credentials,
                                                      timeout=90, allow_fail=True)
                    typed = proof.node_receipt(reply, MODE, S, p.all_secrets)
                except BaseException:
                    self.sticky()
                    state["status"] = "CHILD_RESULT_UNCONFIRMED"
                    raise
                stopped = typed["status"] == "STOPPED"
                state["status"] = "CHILD_TERMINAL_STOP" if stopped else "CHILD_PASS_PENDING_OBSERVATION"
                if stopped:
                    p._required_safety_first_exception(S.Held(customer.STOP), stage)
                    if typed.get("pools") not in {"END_RESOLVED", "NOT_OPENED"} or any(
                        row and row["owner_failure"] in {"database_unavailable", "commit_unconfirmed"}
                        for row in typed.get("attempts", {}).values()
                    ):
                        self.sticky()
                state["node"] = p.write_safe("customer-prior-fingerprint-node.json", typed)
                p.save()
                S.require(not stopped, customer.STOP)
            return typed

        def run_child(self):
            p = self.program
            self.set_stage(STAGE)
            state = self.report["known_customer"]
            migrations = self.report["migration_results"]
            S.require(renewal.native_gate(self.report["native_results"]) and not self.transport.unknown
                      and migrations[-1]["no_pending_message_observed"] is True
                      and self.report["targets"][self.name]["finalization"] == "PASS" and p.STATE.get("activated") is True, customer.ENTRY)
            target = self.observed_target()
            S.require(target["container_id"] == self.resources.cid and target["network"] == "none"
                      and target["published_ports"] is False, customer.ENTRY)
            native = self.artifact("noop-native-before.json")
            baseline_ledger = self.artifact("noop-ledger-observation.json")
            baseline_fingerprints = self.artifact("initial-after-noop-fingerprints.json")
            fixture = S.unique_json(self.blobs[f"{customer.PROOF}/fixture.json"])
            table_fixture = S.unique_json(self.blobs[f"{r1.FIXTURE}/fixtures.json"])
            expected = fixture["priorFingerprint"]["observations"]
            self.copy_sources()
            before = self.observe_fingerprint("unborn", table_fixture, expected)
            self.prepare_r1(native)
            seeded = self.observe_fingerprint("r1", table_fixture, expected, before)
            typed = self.invoke_conflict()
            self.observe_fingerprint("conflict", table_fixture, expected, seeded, typed)
            state["modes"][MODE]["status"] = "PASS"
            incoming = p.collect_native(self.name, f"NATIVE_{POST}", "customer-fingerprint-native-after.json")
            registration, ledger = p.ledger_observation(migrations[0], POST)
            final = p.collect_native(self.name, f"NATIVE_{POST}", "customer-fingerprint-native-after-ledger.json")
            comparisons, evidence = p.compare_ledger(registration, ledger, final)
            after = p.fingerprints("customer-fingerprint-after")
            full8 = p.CATALOG["two"].compare_noop(baseline_fingerprints, after)
            S.require(incoming == final == native and ledger == baseline_ledger and len(comparisons["checks"]) == 22
                      and full8["all_eight_columns_unchanged"] is True and full8["history_count"] == 2, PARITY)
            state.update(status=PASS, bounded_conflict_observed=True, container_id=self.resources.cid,
                         volume_created_at=self.resources.volume_birth,
                         post_ledger=p.write_safe("customer-fingerprint-ledger.json", evidence), full8=full8, native_sha256=p.digest(final))
            p.event(STAGE, PASS)

        def postchecks(self):
            prepared, checked, raw = read_closed(root, self.directory / "operation.json", draft=False)
            S.require(raw == self.raw and prepared[1] == self.operation and reviews(self.directory, self.operation, raw, checked) == self.reviews, INPUT)
            state = self.report["known_customer"]
            if self.report["status"] == "PASS_MACHINERY_SUBSET_ONLY":
                S.require(state["status"] == PASS and set(state["checkpoints"]) == set(PHASES)
                          and all(value["status"] == "PASS" for value in state["checkpoints"].values())
                          and state["modes"][MODE]["status"] == "PASS" and not self.transport.unknown, STATE)
            self.report["immutable_source_postcheck"] = "PASS"
            if self.transport.unknown:
                self.report["postcheck_remote_uncertainty_retained"] = True

    Owner.root = root
    return Owner


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="operation", required=True)
    for action in ("prepare", "verify", "execute"):
        current = commands.add_parser(action)
        current.add_argument("--tool-archive" if action == "prepare" else "--packet", type=Path, required=True)
        if action == "execute":
            current.add_argument(EXECUTE, action="store_true", dest="approved")
        else:
            current.add_argument("--draft", action="store_true")
            current.add_argument("--draft-checkout", type=Path)
    args = cli.parse_args(argv)
    try:
        draft = getattr(args, "draft", False)
        root = root_path(getattr(args, "draft_checkout", None), draft)
        if args.operation == "prepare":
            print(json.dumps(prepare(root, args.tool_archive, draft=draft)))
            return 0
        if args.operation == "execute" and not args.approved:
            raise ValueError(STAGE + "_EXPLICIT_EXECUTION_REQUIRED")
        prepared, context, raw = read_closed(root, args.packet, draft=draft)
        S, P = context[3][0].S, context[3][0].P
        if args.operation == "verify":
            print(S.encode({"state": "HELD_VERIFIED", "runtime": "NOT_RUN", "sha256": S.sha(raw)}).decode(), end="")
            return 0
        directory, packet = prepared[:2]
        approved = reviews(directory, packet, raw, context)
        os.umask(0o077)
        P.write_new(directory / "attempt.json", S.encode({"run_id": packet["run_id"], "packet_sha256": S.sha(raw), "reviews": approved}))
        two = context[3][2]
        signal.signal(signal.SIGTERM, two.interrupt)
        signal.signal(signal.SIGHUP, two.interrupt)
        return owner_type(root, context)(prepared, raw, approved).run()
    except BaseException as error:
        code = getattr(error, "code", str(error))
        print(code if type(code) is str and re.fullmatch(r"[A-Z0-9_]{1,100}", code) else STAGE + "_HELD")
        return 1


if __name__ == "__main__":
    sys.exit(main())
