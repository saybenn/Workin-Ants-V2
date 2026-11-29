"""Exact guard and observed prerequisite evidence for the ten Consent denials."""

import hashlib
import json
from datetime import datetime
import re

CASE_ID = "P0C-IMMUTABLE-01"
ASSERTION = "control.foreign_consent"
ASSERTION_SHA = "99b65465f843b9078ffe015e99189aeeca82d82cf0db79cd261489cd90b64518"
ASSERTION_FULL_SHA = "22381e6f85057066fdd3d0e9a33776091343fc21a9db1731721309e92b908a76"
CASES = {
    "foreign-user": ("user_id", 4),
    "foreign-content": ("content_revision_id", 17),
    "wrong-action-owner": ("action_owner", 17),
    "wrong-action": ("action", 17),
    "wrong-context-owner": ("context_owner", 17),
    "wrong-context-kind": ("context_kind", 17),
    "wrong-context-id": ("context_id", 17),
    "wrong-rendered-hash": ("presentation_hash", 17),
    "missing-presentation-edge": ("presentation", 6),
    "missing-content-edge": ("contentRevision", 7),
}
EDGES = {"missing-presentation-edge", "missing-content-edge"}
COUNTS = (0, 3, 7, 10, 13, 16, 19, 22, 25, 28, 31)
BODY = "61dc444ce22f462fbbfcfa706f0cfdce5a7e16a028592b51d1fec07fa219e7ae"
FUNCTION = "platform_private.consent_guard()"
ACCEPTED_AT = "__OBSERVED_PRESENTED_AT__"
TIME_FORMAT = re.compile(r"20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{6}Z")
HASH = re.compile(r"[0-9a-f]{64}")
PASS = "PASS_TEN_FOREIGN_CONSENT_SCOPE_DENIALS_ONLY"
RESULT_SCHEMA = "workinants.cloud-f0-consent-foreign-result.v1"
RESULT_LEAF = "consent-foreign-results.json"
STAGE = "CONSENT_FOREIGN_DENIALS"
STOP = "STOPPED_OR_UNCONFIRMED"


class Held(ValueError):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def need(check, code):
    if not check:
        raise Held(code)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def timestamp(value):
    if type(value) is not str or not TIME_FORMAT.fullmatch(value):
        return False
    try:
        datetime.fromisoformat(value)
    except ValueError:
        return False
    return True


def bind_time(sql, presented_at):
    need(type(sql) is str and sql.count(ACCEPTED_AT) == 1 and timestamp(presented_at),
         "FOREIGN_SYNTHETIC_PRESENTATION_TIME")
    return sql.replace(ACCEPTED_AT, "'" + presented_at + "'")


def markers(name):
    need(name in CASES, "FOREIGN_CASE_SCOPE")
    stem = "WA_CF_" + name.upper().replace("-", "_")
    return stem + "_BEFORE", stem + "_AFTER"


def expected_preread(name):
    return {
        "presentation_count": int(name != "missing-presentation-edge"),
        "content_count": int(name != "missing-content-edge"),
        "visible_binding_exact": True,
        "current_subject_matches": True,
        "submitted_subject_matches": name != "foreign-user",
        "payload_mismatch_count": int(name not in EDGES),
        "strict_params_off": True,
    }


def anchor(value):
    return (type(value) is dict and set(value) == {"count", "full_binding_exact", "presented_at"}
            and type(value["count"]) is int and value["count"] == 1
            and value["full_binding_exact"] is True and timestamp(value["presented_at"]))


def expected_diagnostic(name):
    line = CASES[name][1]
    if line in (6, 7):
        return "P0002", "query returned no rows", "SQL statement", "exec_stmt_execsql", "4378"
    if line == 4:
        return "42501", "accepting subject is not current principal", "RAISE", "exec_stmt_raise", "3897"
    return "P0001", "exact consent binding required", "RAISE", "exec_stmt_raise", "3897"


def denial_receipt(name, exit_code, rows, acknowledged, stderr):
    before, _ = markers(name)
    state, message, statement, routine, native_line = expected_diagnostic(name)
    if not (type(exit_code) is int and exit_code == 3 and rows == [before]
            and acknowledged is False and type(stderr) is str and len(stderr) <= 512):
        return None
    head = rf"(?:psql:(?:<stdin>|-):[1-9][0-9]{{0,5}}: )?ERROR:[ \t]+{state}: [ ]*{re.escape(message)}"
    source = rf"CONTEXT:[ \t]+PL/pgSQL function {re.escape(FUNCTION)} line {CASES[name][1]} at {statement}"
    native = rf"LOCATION:[ \t]+{routine}, pl_exec\.c:{native_line}"
    if re.fullmatch(f"{head}\n{source}\n{native}\n", stderr.replace("\r\n", "\n")) is None:
        return None
    return {"terminal_exit_3": True, "before_marker_only": True, "no_success_acknowledgment": True,
            "sqlstate": state, "source_body_line": CASES[name][1], "source_body_sha256": BODY,
            "source_statement": statement, "native_location": f"{routine}@pl_exec.c:{native_line}"}


def identity_delta(before, after, tables, predecessor):
    if not (predecessor.state_matches(before, before, tables)
            and predecessor.state_matches(after, after, tables)
            and all(row["count"] == 0 and row["sha256"] == sha(b"[]") for row in before)):
        return False
    expected = {"app.users", "app.user_security_profiles"}
    return all(
        (new["count"] == 2 and new["sha256"] != old["sha256"]) if old["table"] in expected else new == old
        for old, new in zip(before, after, strict=True))


def snapshot_sql(template, grant_ids, predecessor):
    marker = predecessor.GRANT_EXCLUSION
    need(type(grant_ids) is tuple and len(grant_ids) in COUNTS and len(set(grant_ids)) == len(grant_ids)
         and all(predecessor.uuid4(value) for value in grant_ids) and template.count(marker) == 1, "FOREIGN_ISSUER_EXCLUSIONS")
    array = "ARRAY[" + ",".join(f"'{value}'::uuid" for value in grant_ids) + "]::uuid[]"
    return template.replace(marker, array)


def retention_expected(count):
    return {"exact_count": count, "all_immutable_fields_equal": True,
            "issuer_owned": True, "revoked_false": True, "unexpired": True}


def passes(value, recipe, predecessor):
    if (type(value) is not dict or value.get("status") != PASS or value.get("first_failure") is not None
            or value.get("complete_final_client_closure") is not True or value.get("evidence_complete") is not True
            or value.get("remote_outcome_unconfirmed") is not False or value.get("posture") != "D"
            or type(value.get("assertion_promotions")) is not int or value["assertion_promotions"] != 0):
        return False
    tables = recipe["full42_tables"]
    states = value.get("table_observations")
    if type(states) is not dict or set(states) != {"before_seed", "after_seed", "after_cases"}:
        return False
    before, baseline, after_cases = (states[field] for field in ("before_seed", "after_seed", "after_cases"))
    if (not identity_delta(before, baseline, tables, predecessor) or type(after_cases) is not dict
            or after_cases.keys() != CASES.keys()):
        return False
    cases = value.get("results")
    records = value.get("operations")
    if (type(cases) is not list or len(cases) != len(CASES)
            or type(records) is not list or not all(type(record) is dict for record in records)):
        return False
    retention = [row for row in records if row.get("stage") == "ISSUER_RETENTION"]
    if len(retention) != len(CASES):
        return False
    for name, count, observed, issued, spec in zip(CASES, COUNTS[1:], cases, retention, recipe["cases"], strict=True):
        factor, body_line = CASES[name]
        state, _reason, statement, routine, native_line = expected_diagnostic(name)
        diagnostic = {"terminal_exit_3": True, "before_marker_only": True, "no_success_acknowledgment": True,
                      "sqlstate": state, "source_body_line": body_line, "source_body_sha256": BODY,
                      "source_statement": statement, "native_location": f"{routine}@pl_exec.c:{native_line}"}
        if type(observed) is not dict or not anchor(observed.get("anchor")):
            return False
        expected = {
            "case": name, "factor": factor, "status": "PASS_EXACT_DENIED_ROLLBACK_ONLY",
            "diagnostic": diagnostic, "anchor": observed["anchor"], "preread": expected_preread(name),
            "alternate_content_present": name == "foreign-content",
            "omitted_relation_only": name in EDGES, "bound_time_verified": True,
            "app_and_issuer_closed": True, "tables_unchanged": 42, "original_triggers_verified": 100,
            "issued_grants_exact": count, "exact_case_residue_zero": True, "native_catalog_unchanged": True,
        }
        checkpoint = after_cases[name]
        if (spec["name"] != name or canonical(observed) != canonical(expected)
                or type(checkpoint) is not dict or set(checkpoint) != {"rows", "excluded_issuer_grant_count"}
                or type(checkpoint["excluded_issuer_grant_count"]) is not int or checkpoint["excluded_issuer_grant_count"] != count
                or not predecessor.state_matches(baseline, checkpoint["rows"], tables)
                or canonical(issued) != canonical({"stage": "ISSUER_RETENTION", "case": name, "grants_exact": count,
                    "all_21_columns_verified": True, "observed": retention_expected(count)})):
            return False
    return True
