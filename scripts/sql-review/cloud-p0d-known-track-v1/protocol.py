"""Validate the bounded first-Free Track child before releasing a phase."""

import json
import re
from uuid import UUID

SCHEMA = "workinants.p0d-known-track-node.v1"
OUTCOMES = {
    "CUSTOMER": "created", "SCHEDULE": "scheduled", "CLAIM": "claimed",
    "ENROLL": "enrolled", "REPLAY": "replay", "FAULT_CUSTOMER": "created",
    "FAULT_SCHEDULE": "scheduled", "FAULT_CLAIM": "claimed",
    "LATE_FAILURE": "rolled_back", "RETRY": "enrolled", "STALE": "unavailable",
}
PHASES = ("INIT", *OUTCOMES, "FINISH")
CLAIMS = {"CLAIM", "FAULT_CLAIM"}
CLOCK_PHASES = CLAIMS | {"STALE"}
LIVE_PHASES = {"ENROLL", "REPLAY", "LATE_FAILURE", "RETRY"}
TRACK_PHASES = LIVE_PHASES | {"STALE"}
LEASE_MS = 18000
HASH = re.compile(r"[0-9a-f]{64}")
XID = re.compile(r"[1-9][0-9]{0,19}")
SQLSTATE = re.compile(r"[0-9A-Z]{5}")
VALIDATION = "P0D_TRACK_RECEIPT_UNCONFIRMED"
ENTRY_CODES = {"DRIVER_IDENTITY", "FIXTURE_UNCONFIRMED", "UNEXPECTED_FAILURE"}
INIT_CODES = {"CREDENTIAL_FORMAT", "INPUT_FORMAT", "SESSION_DEADLINE", "UNEXPECTED_FAILURE"}
UNCERTAIN = {"OWNER_DATABASE_UNAVAILABLE", "OWNER_COMMIT_UNCONFIRMED", "TRANSACTION_UNCONFIRMED",
             "OBSERVATION_UNCONFIRMED", "OUTCOME_UNCONFIRMED", "UNEXPECTED_FAILURE"}
CODES = ENTRY_CODES | INIT_CODES | UNCERTAIN | {
    "PHASE_ORDER", "CLOCK_SAMPLE_OUT_OF_RANGE", "LEASE_WINDOW_UNCONFIRMED", "POOL_CLOSE_UNCONFIRMED",
    "SOURCE_RESULT_UNCONFIRMED", "SCHEDULE_RESULT_UNCONFIRMED", "LEASE_RESULT_UNCONFIRMED",
    "OWNER_TARGET_MISMATCH", "OWNER_CONTEXT_DENIED", "OWNER_TRANSACTION_CLOSED", "OWNER_ROLLED_BACK",
}
DIAGNOSTIC_STEPS = {
    "RUNTIME_BACKEND", "ISSUER_BACKEND", "ISSUER_GRANT", "REQUEST_BIND", "LEASE_BIND", "SOURCE_CLOCK",
    "WORK_READ", "WORK_INSERT", "WORK_UPDATE", "COMMAND_READ", "CUSTOMER_WRITE", "TRACK_LIVE_WORK",
    "TRACK_INTENT", "TRACK_CATALOG", "TRACK_EFFECT_MATCH", "TRACK_ATTACHMENT", "TRACK_COMMAND_INSERT",
    "TRACK_COMMAND_COMMIT", "TRACK_EFFECT", "TRACK_INBOX", "TRACK_WORK_LINK", "TRACK_SUBSCRIPTION", "TRACK_SELECTION",
    "TRACK_HISTORY", "TRACK_GRANT", "TRACK_ENROLLMENT", "TRACK_EVIDENCE", "TRACK_ATTEMPT",
}
BASE = {"schema", "phase", "sequence", "status", "pools_closed"}


class Held(ValueError):
    code = VALIDATION


def need(value):
    if not value:
        raise Held(VALIDATION)


def timestamp(value):
    return type(value) is int and 10**12 <= value < 10**13


def digest(value):
    return type(value) is str and HASH.fullmatch(value) is not None


def parse(raw):
    def object_pairs(items):
        value = dict(items)
        need(len(value) == len(items))
        return value

    def invalid(_):
        raise Held(VALIDATION)

    need(type(raw) is bytes and 0 < len(raw) <= 2048 and raw.isascii() and b"\x00" not in raw)
    try:
        return json.loads(raw, object_pairs_hook=object_pairs, parse_constant=invalid, parse_float=invalid)
    except (ValueError, RecursionError):
        raise Held(VALIDATION) from None


def phase_message(phase, server_ms=None):
    need(phase in PHASES and phase != "INIT")
    message = {"phase": phase}
    if phase in CLOCK_PHASES:
        need(timestamp(server_ms))
        message["server_ms"] = server_ms
    else:
        need(server_ms is None)
    return (json.dumps(message, separators=(",", ":")) + "\n").encode()


def terminal_stop(body, expected, acknowledged, process_exit):
    need(set(body) == BASE | {"code", "outcome_unconfirmed", "diagnostic"}
         and not acknowledged and type(process_exit) is int and process_exit == 1
         and type(body["code"]) is str and body["code"] in CODES
         and type(body["outcome_unconfirmed"]) is bool)
    diag = body["diagnostic"]
    if diag is not None:
        need(type(diag) is dict and set(diag) == {"step", "rows", "sqlstate"}
             and type(diag["step"]) is str and diag["step"] in DIAGNOSTIC_STEPS
             and (diag["rows"] is None or type(diag["rows"]) is int and 0 <= diag["rows"] <= 32)
             and (diag["sqlstate"] is None or type(diag["sqlstate"]) is str
                  and SQLSTATE.fullmatch(diag["sqlstate"])))
    if body["phase"] == "ENTRY":
        need(expected == "INIT" and body["sequence"] == 0 and body["code"] in ENTRY_CODES
             and body["pools_closed"] and not body["outcome_unconfirmed"] and diag is None)
    else:
        need(body["phase"] == expected and body["sequence"] == PHASES.index(expected))
        if expected == "INIT":
            need(body["code"] in INIT_CODES and body["pools_closed"] and diag is None)
        need(body["outcome_unconfirmed"] is (not body["pools_closed"] or body["code"] in UNCERTAIN))
    return body


def transaction(value, terminal, *, grant=False):
    fields = {"pid", "xid", "terminal"} | ({"grant_id"} if grant else set())
    need(type(value) is dict and set(value) == fields and type(value["pid"]) is int
         and 0 < value["pid"] < 2**31 and type(value["xid"]) is str and XID.fullmatch(value["xid"])
         and value["terminal"] == terminal)
    if grant:
        need(type(value["grant_id"]) is str and len(value["grant_id"]) == 36)
        try:
            identity = UUID(value["grant_id"])
        except ValueError:
            raise Held(VALIDATION) from None
        need(identity.version == 4 and str(identity) == value["grant_id"])


def phase_result(body, expected, server_ms):
    need(body["outcome"] == OUTCOMES[expected])
    transaction(body["runtime"], "rollback" if expected == "LATE_FAILURE" else "commit")
    transaction(body["issuer"], "commit", grant=True)
    need(all(body["runtime"][field] != body["issuer"][field] for field in ("pid", "xid")))
    lease = body["lease"]
    if expected in CLAIMS:
        need(timestamp(server_ms) and type(lease) is dict and set(lease) == {"fence", "deadline_ms", "lease_digest_sha256"}
             and type(lease["fence"]) is int and lease["fence"] == 1 and timestamp(lease["deadline_ms"])
             and lease["deadline_ms"] == server_ms + LEASE_MS and digest(lease["lease_digest_sha256"]))
    else:
        need(lease is None)
    track = body["track"]
    if expected in TRACK_PHASES:
        need(type(track) is dict and set(track) == {"result_sha256", "live_work_at_ms", "live_work_rows", "attempt_insert_count",
                                                  "attachment_rows", "injected_after_attachment"}
             and all(type(track[field]) is int for field in ("live_work_rows", "attempt_insert_count", "attachment_rows"))
             and track["live_work_rows"] == (0 if expected == "STALE" else 1)
             and track["attempt_insert_count"] == (0 if expected in {"REPLAY", "STALE"} else 1)
             and track["attachment_rows"] == (0 if expected == "STALE" else 1)
             and track["injected_after_attachment"] is (expected == "LATE_FAILURE"))
        need(track["live_work_at_ms"] is None if expected == "STALE" else timestamp(track["live_work_at_ms"]))
        need(track["result_sha256"] is None if expected in {"LATE_FAILURE", "STALE"} else digest(track["result_sha256"]))
    else:
        need(track is None)


def receipt(raw, expected, *, acknowledged, process_exit, server_ms=None):
    """Accept only exact sent/acknowledged phase evidence and closed terminal status."""
    need(expected in PHASES and type(acknowledged) is bool)
    body = parse(raw)
    need(type(body) is dict and BASE <= body.keys() and body["schema"] == SCHEMA
         and type(body["sequence"]) is int and type(body["pools_closed"]) is bool)
    if body["status"] == "STOPPED":
        return terminal_stop(body, expected, acknowledged, process_exit)
    need(body["phase"] == expected and body["sequence"] == PHASES.index(expected) and body["pools_closed"] is True)
    if expected == "INIT":
        need(set(body) == BASE and body["status"] == "READY" and acknowledged and process_exit is None)
    elif expected == "FINISH":
        need(set(body) == BASE | {"assertion_promotions"} and body["status"] == "PASS" and not acknowledged
             and type(process_exit) is int and process_exit == 0
             and type(body["assertion_promotions"]) is int and body["assertion_promotions"] == 0)
    else:
        need(set(body) == BASE | {"outcome", "lease", "runtime", "issuer", "track"} and body["status"] == "PHASE_PASS"
             and acknowledged and process_exit is None)
        phase_result(body, expected, server_ms)
    return body
