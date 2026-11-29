"""Strict typed evidence for the finite native AgeGate denial cases."""

import ast
import json
import re

import prepare

PASS = "PASS_FOUR_AGEGATE_NATIVE_APP_ACL_DENIALS_ONLY"
RESULT_SCHEMA = "workinants.cloud-agegate-immutable-result.v1"
RESULT_LEAF = "agegate-immutable-results.json"
STATE = "AGEGATE_STATE_UNCONFIRMED"
NATIVE = "AGEGATE_NATIVE_TABLE_DENIAL_UNCONFIRMED"
HASH = re.compile(r"[0-9a-f]{64}")
EMPTY = prepare.sha(b"[]")


def native_parser(raw):
    """Use just the digest-pinned native diagnostic parser and its pure dependencies."""
    prepare.need(prepare.sha(raw) == prepare.PINS[prepare.NATIVE_PARSER], "AGEGATE_NATIVE_PARSER_PIN")
    tree = ast.parse(raw, filename=prepare.NATIVE_PARSER)
    names = {"clean_text", "source_position_matches", "native_diagnostic"}
    constants = {"HEADER", "LOCATION"}
    functions = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in names]
    declarations = [node for node in tree.body if isinstance(node, ast.Assign) and len(node.targets) == 1
                    and isinstance(node.targets[0], ast.Name) and node.targets[0].id in constants]
    prepare.need({node.name for node in functions} == names and len(functions) == len(names)
                 and {node.targets[0].id for node in declarations} == constants and len(declarations) == len(constants),
                 "AGEGATE_NATIVE_PARSER_SHAPE")
    namespace = {"re": re}
    projection = ast.fix_missing_locations(ast.Module(body=[*declarations, *functions], type_ignores=[]))
    exec(compile(projection, prepare.NATIVE_PARSER, "exec", dont_inherit=True), namespace)
    return namespace["native_diagnostic"]


def accept_acl(value):
    return type(value) is dict and value.keys() == prepare.EXPECTED_ACL.keys() and all(
        value[key] is expected for key, expected in prepare.EXPECTED_ACL.items())


def safe_scope(value):
    return (type(value) is dict and set(value) == prepare.FIXTURE_FLAGS | prepare.FINGERPRINTS
            and all(type(value[key]) is bool for key in prepare.FIXTURE_FLAGS)
            and all(value[key] is None or type(value[key]) is str and HASH.fullmatch(value[key]) is not None
                    for key in prepare.FINGERPRINTS))


def accept_scope(value):
    return (safe_scope(value) and all(value[key] for key in prepare.FIXTURE_FLAGS)
            and all(type(value[key]) is str for key in prepare.FINGERPRINTS))


def safe_full42(value, tables):
    return (type(value) is list and len(value) == len(tables) == len(set(tables)) == 42
            and all(type(row) is dict and row.keys() == {"table", "count", "sha256"} and row["table"] == name
                    and type(row["count"]) is int and 0 <= row["count"] <= 8192
                    and type(row["sha256"]) is str and HASH.fullmatch(row["sha256"]) is not None
                    and (row["count"] == 0) is (row["sha256"] == EMPTY)
                    for row, name in zip(value, tables, strict=True)))


def unborn(value, tables):
    return safe_full42(value, tables) and all(row["count"] == 0 for row in value)


def seeded(value, tables):
    return safe_full42(value, tables) and all(
        row["count"] == int(row["table"] in prepare.FIXTURE_TABLES) for row in value)


def guard_receipt(name, parser, sql, acl, exit_code, rows, ack, stderr):
    before, _ = prepare.markers(name)
    table, verb = prepare.CASES[name]
    exact_terminal = type(exit_code) is int and exit_code == 3 and rows == [before] and ack is False
    if not (exact_terminal and accept_acl(acl) and type(stderr) is str and len(stderr) <= 512
            and stderr.endswith("\n") and "\n\n" not in stderr.replace("\r\n", "\n")):
        return None
    metadata = {
        "schema_usage": acl["schema_usage"],
        "required_permission_missing": (not acl["update_table"] and not acl["update_any_column"])
                                       if verb == "UPDATE" else not acl["delete_table"],
        "missing_referenced_columns": [],
    }
    statements = sql.splitlines()
    if len(statements) != 4 or not statements[1].startswith(verb + " "):
        return None
    result = parser(stderr, {"table": table}, metadata, statements[1])
    if (result["matched"] is not True or result["observed_gate"] != "TABLE"
            or result["native_location"] != "aclcheck_error@aclchk.c" or result["native_object"] != table
            or result["sqlstate"] != "42501" or result["native_column"] is not None or
            result["selected_column_isolation_claimed"] is not False):
        return None
    return {
        "terminal_client_exit_3": True, "before_marker_only": True, "no_success_acknowledgment": True,
        "sqlstate": "42501", "native_object": table, "native_gate": "TABLE",
        "native_location": "aclcheck_error@aclchk.c", "source_position_verified": result["source_position_verified"],
    }


def strict_json(raw):
    def unique(items):
        value = dict(items)
        prepare.need(len(items) == len(value), "AGEGATE_DUPLICATE_JSON_FIELD")
        return value

    def invalid(_):
        raise prepare.Held("AGEGATE_NONFINITE_JSON")

    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def child_passes(value, recipe):
    if (type(value) is not dict or value.get("status") != PASS or value.get("first_failure") is not None
            or value.get("complete_final_client_closure") is not True or value.get("evidence_complete") is not True
            or value.get("remote_outcome_unconfirmed") is not False or value.get("posture") != "D"
            or type(value.get("assertion_promotions")) is not int or value["assertion_promotions"] != 0):
        return False
    tables = recipe["full42_tables"]
    initial, baseline = value.get("unborn"), value.get("seeded")
    if (not unborn(initial, tables) or type(baseline) is not dict or set(baseline) != {"full42", "fixture"}
            or not seeded(baseline["full42"], tables) or not accept_scope(baseline["fixture"])):
        return False
    cases = value.get("results")
    readbacks = value.get("readbacks")
    if (type(cases) is not list or len(cases) != len(prepare.CASES)
            or type(readbacks) is not dict or readbacks.keys() != prepare.CASES.keys()):
        return False
    for item, (name, (table, verb)) in zip(cases, prepare.CASES.items(), strict=True):
        if (type(item) is not dict or item.get("case") != name or item.get("verb") != verb
                or item.get("status") != "PASS_EXACT_APP_TABLE_ACL_ROLLBACK"
                or item.get("app_backend_absent") is not True or item.get("all_other_clients_absent") is not True
                or item.get("native_catalog_unchanged") is not True or item.get("all_100_triggers_restored") is not True
                or item.get("same_app_tuple") is not True or not accept_acl(item.get("acl"))
                or prepare.canonical(item.get("after")) != prepare.canonical(baseline)
                or prepare.canonical(readbacks[name]) != prepare.canonical(baseline)):
            return False
        denial = item.get("diagnostic")
        if type(denial) is not dict or type(denial.get("source_position_verified")) is not bool:
            return False
        required = {
            "terminal_client_exit_3": True, "before_marker_only": True, "no_success_acknowledgment": True,
            "sqlstate": "42501", "native_object": table, "native_gate": "TABLE",
            "native_location": "aclcheck_error@aclchk.c", "source_position_verified": denial["source_position_verified"],
        }
        if prepare.canonical(required) != prepare.canonical(denial):
            return False
    return True
