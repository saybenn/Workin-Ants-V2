"""Read back the original Track effect across exact Work reclaim and acknowledgment."""

from hashlib import sha256
import json


EARLY_PHASES = ("UNBORN", "SEEDED", "INIT", "CUSTOMER", "SCHEDULE", "CLAIM", "ENROLL", "FINISH")
RECOVERY_PHASES = ("RECLAIM", "OLD_FENCE", "COMPLETE", "COMPLETE_AGAIN")


def recovery_sql(previous):
    """Retain the prior projection with the exact recovery and completed Work shapes."""
    replacements = {
        b"AND w.next_attempt_at IS NULL AND w.state='leased' AND w.fence=1 AND w.attempt_count=1":
            b"AND w.next_attempt_at IS NULL AND w.state IN ('leased','completed') AND w.fence IN (1,2) AND w.attempt_count=w.fence",
        b"AND e.source_revision=0 AND e.fence=w.fence AND e.result_schema_id=c.result_schema_id":
            b"AND e.source_revision=0 AND e.fence=1 AND e.result_schema_id=c.result_schema_id",
        b"AND a.attempt_number=w.attempt_count AND a.fence=w.fence AND a.worker_id='lease-revoke-worker.v1'":
            b"AND a.attempt_number=1 AND a.fence=e.fence AND a.worker_id='lease-revoke-worker.v1'",
    }
    for old, new in replacements.items():
        if previous.count(old) != 1:
            raise ValueError("P0D_TRACK_RECOVERY_PROJECTION_UNCONFIRMED")
        previous = previous.replace(old, new)
    return previous


class RecoveryObservation:
    def __init__(self, previous, recovery_grants):
        self.previous = previous
        self.read_scope = previous.read_scope
        self.read_grants = previous.read_grants
        self.recovery_grants = recovery_grants
        previous.need(set(recovery_grants) == set(RECOVERY_PHASES), "GRANT_BINDING")
        previous.DELTAS.update({
            "RECLAIM": {previous.WORK_TABLE: 0, previous.GRANT_TABLE: 1},
            "OLD_FENCE": {previous.GRANT_TABLE: 1},
            "COMPLETE": {previous.WORK_TABLE: 0, previous.GRANT_TABLE: 1},
            "COMPLETE_AGAIN": {previous.GRANT_TABLE: 1},
        })

    def pair_expected(self, scope, grants, full42, previous, phase, node, fixture, expected_grants, tables):
        prior_checks = self.previous
        if phase in EARLY_PHASES:
            return prior_checks.pair_expected(scope, grants, full42, previous, phase, node, fixture, expected_grants, tables)

        prior_checks.need(phase in RECOVERY_PHASES and previous is not None and node["phase"] == phase
                          and node["pools_closed"] is True, "PHASE")
        prior_checks.compare42(full42, previous["full42"], phase, tables)
        prior_checks.compare_grants(grants, previous["grants"], phase, node, self.recovery_grants)
        prior_checks.need(grants["count"] == full42[prior_checks.GRANT_TABLE]["count"] and scope["restricted_clients"] == 0
                          and all(scope["seed"].values()) and scope["seed"] == previous["scope"]["seed"], "SEED_OR_GRANT_COUNT")
        current, prior = scope["cases"], previous["scope"]["cases"]
        prior_checks.need(current["rollback"] == prior["rollback"], "CUSTOMER_PERSISTENCE")
        row, old = current["primary"], prior["primary"]
        prior_checks.need(row["customer"] == old["customer"] and row["track"] == old["track"]
                          and row["track"]["coherent"] and row["track"]["count"] == 12, "TRACK_PERSISTENCE")
        work, before = row["work"], old["work"]
        original = fixture["cases"]["primary"]["rows"]
        prior_checks.need(work is not None and before is not None and work["identity_exact"] and work["fence"] == 2
                          and work["attempt"] == 2 and work["effect_id"] == before["effect_id"] == original["effect"]
                          and work["identity_sha256"] == before["identity_sha256"], "WORK_ATTACHMENT")
        if phase == "RECLAIM":
            lease = node["lease"]
            prior_checks.need(before["state"] == work["state"] == "leased" and before["fence"] == before["attempt"] == 1
                              and work["deadline_ms"] == lease["deadline_ms"] > before["deadline_ms"]
                              and work["lease_digest_sha256"] == lease["lease_digest_sha256"] != before["lease_digest_sha256"]
                              and work["mutation_xid"] == node["runtime"]["xid"] and work["live"], "WORK_CLAIM")
        elif phase == "COMPLETE":
            mutable = {"state", "mutation_xid", "row_sha256", "without_attachment_sha256", "live"}
            expected = json.dumps(["enrolled", "0", original["enrollment"]], separators=(",", ":")).encode("ascii")
            prior_checks.need(before["state"] == "leased" and work["state"] == "completed" and not work["live"]
                              and work["mutation_xid"] == node["runtime"]["xid"] and work["row_sha256"] != before["row_sha256"]
                              and all(work[field] == before[field] for field in prior_checks.WORK_FIELDS - mutable)
                              and node["track"]["result_sha256"] == sha256(expected).hexdigest(), "TRACK_RESULT")
        else:
            needed_state = "leased" if phase == "OLD_FENCE" else "completed"
            prior_checks.need(prior_checks.same_work(work, before) and work["state"] == needed_state
                              and node["track"]["live_work_rows"] == 0, "WORK_PERSISTENCE")
