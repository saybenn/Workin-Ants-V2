"""Validate the finite known-account Node reply before further SQL."""

import json
import re

SCHEMA = "workinants.p0e-known-identity-node.v1"
PHASES = ("INIT", "ACTIVE", "BOUND_GRANT_REVOKED", "FINISH")
VALIDATION = "P0E_KNOWN_IDENTITY_RECEIPT_UNCONFIRMED"
HASH = re.compile(r"[0-9a-f]{64}")
XID = re.compile(r"[1-9][0-9]{0,19}")
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}")
SQLSTATE = re.compile(r"[A-Z0-9]{5}")
BASE = {"schema", "phase", "sequence", "status", "pools_closed"}
ENTRY_CODES = {"DRIVER_IDENTITY", "FIXTURE_UNCONFIRMED", "UNEXPECTED_FAILURE"}
INIT_CODES = {"CREDENTIAL_FORMAT", "INPUT_FORMAT", "SESSION_DEADLINE", "UNEXPECTED_FAILURE"}
UNCERTAIN = {"TRANSACTION_UNCONFIRMED", "OBSERVATION_UNCONFIRMED", "OUTCOME_UNCONFIRMED", "UNEXPECTED_FAILURE",
             "OWNER_DATABASE_UNAVAILABLE", "OWNER_COMMIT_UNCONFIRMED"}
CODES = ENTRY_CODES | INIT_CODES | UNCERTAIN | {"PHASE_ORDER", "POOL_CLOSE_UNCONFIRMED", "OWNER_TARGET_MISMATCH",
    "OWNER_CONTEXT_DENIED", "OWNER_TRANSACTION_CLOSED", "OWNER_ROLLED_BACK"}
STEPS = {"RUNTIME_BACKEND", "ISSUER_BACKEND", "ISSUER_GRANT", "REQUEST_BIND", "REVOCATION_BACKEND", "REVOCATION_READ",
         "REVOCATION_UPDATE", "KNOWN_ACCOUNT_READ"}


class Held(ValueError):
    code = VALIDATION


def need(ok):
    if not ok:
        raise Held(VALIDATION)


def matches(value, pattern):
    return type(value) is str and pattern.fullmatch(value) is not None


def integer(value, lo, hi):
    return type(value) is int and lo <= value <= hi


def phase_message(phase):
    need(phase in PHASES[1:])
    return (json.dumps({"phase": phase}, separators=(",", ":")) + "\n").encode()


def parse(raw):
    def unique(pairs):
        value = dict(pairs)
        need(len(value) == len(pairs))
        return value

    def invalid(_):
        raise Held(VALIDATION)

    need(type(raw) is bytes and 0 < len(raw) <= 2048 and raw.isascii())
    try:
        return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid, parse_float=invalid)
    except (ValueError, RecursionError):
        raise Held(VALIDATION) from None


def transaction(value, additional=()):
    need(type(value) is dict and set(value) == {"pid", "xid", "terminal", *additional}
         and integer(value["pid"], 1, 2**31 - 1) and matches(value["xid"], XID) and value["terminal"] == "commit")


def stop(body, expected, acknowledged, process_exit):
    need(set(body) == BASE | {"code", "outcome_unconfirmed", "diagnostic"} and not acknowledged
         and type(process_exit) is int and process_exit == 1 and type(body["code"]) is str and body["code"] in CODES
         and type(body["outcome_unconfirmed"]) is bool)
    diagnostic = body["diagnostic"]
    if diagnostic is not None:
        need(type(diagnostic) is dict and set(diagnostic) == {"step", "rows", "sqlstate"}
             and type(diagnostic["step"]) is str and diagnostic["step"] in STEPS
             and (diagnostic["rows"] is None or integer(diagnostic["rows"], 0, 32))
             and (diagnostic["sqlstate"] is None or matches(diagnostic["sqlstate"], SQLSTATE)))
    if body["phase"] == "ENTRY":
        need(expected == "INIT" and body["sequence"] == 0 and body["code"] in ENTRY_CODES
             and body["pools_closed"] and not body["outcome_unconfirmed"] and diagnostic is None)
        return
    need(body["phase"] == expected and body["sequence"] == PHASES.index(expected))
    if expected == "INIT":
        need(body["code"] in INIT_CODES and body["pools_closed"] and diagnostic is None)
    need(body["outcome_unconfirmed"] is (not body["pools_closed"] or body["code"] in UNCERTAIN))


def business(body, phase):
    revoked = phase == "BOUND_GRANT_REVOKED"
    need(set(body) == BASE | {"outcome", "runtime", "issuer", "revocation", "read_rows", "bound"}
         and body["outcome"] == ("unavailable" if revoked else "confirmed") and body["bound"] is True
         and type(body["read_rows"]) is int and body["read_rows"] == (0 if revoked else 1))
    runtime, issuer, revocation = (body[key] for key in ("runtime", "issuer", "revocation"))
    transaction(runtime)
    transaction(issuer, ("grant_id",))
    need(matches(issuer["grant_id"], UUID) and runtime["pid"] != issuer["pid"] and runtime["xid"] != issuer["xid"])
    if revoked:
        transaction(revocation, ("grant_id", "immutable_sha256", "revoked_at_ms"))
        need(revocation["grant_id"] == issuer["grant_id"] and matches(revocation["immutable_sha256"], HASH)
             and integer(revocation["revoked_at_ms"], 10**12, 10**13-1)
             and all(len({tx[key] for tx in (runtime, issuer, revocation)}) == 3 for key in ("pid", "xid")))
    else:
        need(revocation is None)


def receipt(raw, expected, *, acknowledged, process_exit, server_ms=None):
    need(expected in PHASES and type(acknowledged) is bool and server_ms is None)
    body = parse(raw)
    need(type(body) is dict and BASE <= body.keys() and body["schema"] == SCHEMA
         and type(body["sequence"]) is int and type(body["pools_closed"]) is bool)
    if body["status"] == "STOPPED":
        stop(body, expected, acknowledged, process_exit)
        return body
    need(body["phase"] == expected and body["sequence"] == PHASES.index(expected) and body["pools_closed"] is True)
    if expected == "INIT":
        need(set(body) == BASE and body["status"] == "READY" and acknowledged and process_exit is None)
    elif expected == "FINISH":
        need(set(body) == BASE | {"assertion_promotions"} and body["status"] == "PASS" and not acknowledged
             and type(process_exit) is int and process_exit == 0 and type(body["assertion_promotions"]) is int
             and body["assertion_promotions"] == 0)
    else:
        need(body["status"] == "PHASE_PASS" and acknowledged and process_exit is None)
        business(body, expected)
    return body
