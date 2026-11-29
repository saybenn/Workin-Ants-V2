"""Verify two overlapping pre-update transactions and both exact issuer grants."""

from uuid import UUID

import render

PHASES = ("INIT", "SOURCE", "SCHEDULE", "CLAIM", "FINISH")
OUTCOMES = {"SOURCE": "created", "SCHEDULE": "scheduled", "CLAIM": "single_winner"}
CLOCK_OFFSETS = {"CLAIM": 18000}
VALIDATION = "P0D_KNOWN_WORK_CLAIM_RACE_RECEIPT_UNCONFIRMED"
BASE = {"schema", "phase", "sequence", "status", "pools_closed"}


def bind(previous):
    original_receipt = previous.receipt
    original_grant = previous.grant_observation
    previous.SCHEMA = render.SCHEMA
    previous.PHASES = PHASES
    previous.OUTCOMES = OUTCOMES
    previous.CLOCK_OFFSETS = CLOCK_OFFSETS
    previous.CODES |= {"RACE_UNCONFIRMED"}
    previous.UNCERTAIN |= {"RACE_UNCONFIRMED"}
    previous.VALIDATION = VALIDATION

    def need(value):
        if not value:
            raise previous.Held(VALIDATION)

    previous.Held.code = VALIDATION

    def matches(text, pattern):
        return type(text) is str and pattern.fullmatch(text)

    def tx(value, *, issuer):
        fields = {"pid", "xid", "terminal"} | ({"grant_id"} if issuer else set())
        need(type(value) is dict and set(value) == fields and type(value["pid"]) is int and 0 < value["pid"] < 2**31
             and matches(value["xid"], previous.XID) and value["terminal"] == "commit")
        if issuer:
            need(type(value["grant_id"]) is str and len(value["grant_id"]) == 36)
            try:
                identity = UUID(value["grant_id"])
            except ValueError:
                raise previous.Held(VALIDATION) from None
            need(identity.version == 4 and str(identity) == value["grant_id"])

    def receipt(raw, expected, *, acknowledged, process_exit, server_ms=None):
        body = previous.parse(raw)
        if expected != "CLAIM" or type(body) is not dict or body.get("status") == "STOPPED":
            return original_receipt(raw, expected, acknowledged=acknowledged, process_exit=process_exit, server_ms=server_ms)
        need(set(body) == BASE | {"outcome", "lease", "issuer_overlap", "preupdate_both", "participants"}
             and body["schema"] == render.SCHEMA and body["phase"] == expected and type(body["sequence"]) is int
             and body["sequence"] == PHASES.index(expected) and body["status"] == "PHASE_PASS" and body["pools_closed"] is True
             and body["outcome"] == "single_winner" and body["issuer_overlap"] is body["preupdate_both"] is True and acknowledged is True and process_exit is None
             and type(server_ms) is int and 10**12 <= server_ms < 10**13)
        rows = body["participants"]
        need(type(rows) is list and len(rows) == 2)
        for entry, label in zip(rows, ("first", "second"), strict=True):
            need(type(entry) is dict and set(entry) == {"label", "outcome", "update_rows", "lease", "runtime", "issuer"}
                 and entry["label"] == label and type(entry["update_rows"]) is int and entry["update_rows"] in (0, 1))
            tx(entry["runtime"], issuer=False)
            tx(entry["issuer"], issuer=True)
            if entry["update_rows"] == 1:
                lease = entry["lease"]
                need(entry["outcome"] == "claimed" and type(lease) is dict and set(lease) == {"fence", "deadline_ms", "lease_digest_sha256"}
                     and type(lease["fence"]) is int and lease["fence"] == 1 and type(lease["deadline_ms"]) is int
                     and lease["deadline_ms"] == server_ms + CLOCK_OFFSETS["CLAIM"] and matches(lease["lease_digest_sha256"], previous.HASH)
                     and type(body["lease"]) is dict and body["lease"] == lease
                     and all(type(body["lease"][key]) is type(value) for key, value in lease.items()))
            else:
                need(entry["outcome"] == "unavailable" and entry["lease"] is None)
        need(sum(entry["update_rows"] for entry in rows) == 1
             and len({entry["issuer"]["grant_id"] for entry in rows}) == 2
             and all(len({entry[side][field] for entry in rows for side in ("runtime", "issuer")}) == 4 for field in ("pid", "xid")))
        return body

    def grant_observation(phase, observation, predecessor, worker, node):
        if phase != "CLAIM":
            return original_grant(phase, observation, predecessor, worker)
        grants = observation["grants"]
        retained = {row["id"]: row for row in predecessor}
        by_id = {row["id"]: row for row in grants}
        need(type(observation["count"]) is int and observation["count"] == 4
             and type(observation["distinct_hashes"]) is int and observation["distinct_hashes"] == 4
             and len(predecessor) == 2 and len(retained) == 2 and len(by_id) == len(grants) == 4
             and all(by_id.get(key) == row for key, row in retained.items()))
        participants = node["participants"]
        need(by_id.keys() - retained.keys() == {entry["issuer"]["grant_id"] for entry in participants})
        for entry in participants:
            row = by_id[entry["issuer"]["grant_id"]]
            partial = {"count": 3, "distinct_hashes": 3, "grants": [*predecessor, row]}
            need(original_grant(phase, partial, predecessor, worker) == entry["runtime"]["xid"]
                 and row["pid"] == entry["runtime"]["pid"] and row["issuer_xid"] == entry["issuer"]["xid"])
        return next(entry["runtime"]["xid"] for entry in participants if entry["update_rows"] == 1)

    previous.receipt = receipt
    previous.grant_observation = grant_observation
    return previous
