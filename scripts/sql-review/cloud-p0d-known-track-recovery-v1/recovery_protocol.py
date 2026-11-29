"""Extend the exact reviewed Track pipe validator for known-work recovery."""

from functools import partial


SCHEMA = "workinants.p0d-known-track-recovery-node.v1"
OUTCOMES = {
    "CUSTOMER": "created", "SCHEDULE": "scheduled", "CLAIM": "claimed", "ENROLL": "enrolled",
    "RECLAIM": "claimed", "OLD_FENCE": "unavailable", "COMPLETE": "completed", "COMPLETE_AGAIN": "unavailable",
}
PHASES = ("INIT", *OUTCOMES, "FINISH")
CLAIMS = {"CLAIM", "RECLAIM"}
RECOVERY_TRACK = {"ENROLL", "OLD_FENCE", "COMPLETE", "COMPLETE_AGAIN"}
LEASE_MS = 18000


def phase_result(prior, body, phase, server_ms):
    prior.need(body["outcome"] == OUTCOMES[phase])
    prior.transaction(body["runtime"], "commit")
    prior.transaction(body["issuer"], "commit", grant=True)
    prior.need(all(body["runtime"][field] != body["issuer"][field] for field in ("pid", "xid")))
    lease = body["lease"]
    if phase in CLAIMS:
        prior.need(type(lease) is dict and set(lease) == {"fence", "deadline_ms", "lease_digest_sha256"}
                   and type(lease["fence"]) is int and lease["fence"] == (1 if phase == "CLAIM" else 2)
                   and prior.timestamp(server_ms) and lease["deadline_ms"] == server_ms + LEASE_MS
                   and prior.timestamp(lease["deadline_ms"]) and prior.digest(lease["lease_digest_sha256"]))
    else:
        prior.need(lease is None)

    track = body["track"]
    if phase not in RECOVERY_TRACK:
        prior.need(track is None)
        return
    counts = {"live_work_rows": int(phase in {"ENROLL", "COMPLETE"}),
              "attempt_insert_count": int(phase == "ENROLL"),
              "attachment_rows": int(phase in {"ENROLL", "COMPLETE"}),
              "completion_rows": int(phase == "COMPLETE")}
    prior.need(type(track) is dict and set(track) == set(counts) | {"result_sha256", "live_work_at_ms", "injected_after_attachment"}
               and all(type(track[field]) is int and track[field] == value for field, value in counts.items())
               and track["injected_after_attachment"] is False)
    if counts["live_work_rows"]:
        prior.need(prior.digest(track["result_sha256"]) and prior.timestamp(track["live_work_at_ms"]))
    else:
        prior.need(track["result_sha256"] is None and track["live_work_at_ms"] is None)


def bind(prior):
    """Retain the byte, envelope and terminal checks from the prior isolated validator."""
    prior.SCHEMA = SCHEMA
    prior.OUTCOMES = OUTCOMES
    prior.PHASES = PHASES
    prior.CLAIMS = CLAIMS
    prior.CLOCK_PHASES = CLAIMS
    prior.LIVE_PHASES = RECOVERY_TRACK
    # The inherited observer checks the first enrollment clock. The recovery
    # owner checks clocks for the newly exercised phases against their native rows.
    prior.TRACK_PHASES = {"ENROLL"}
    prior.DIAGNOSTIC_STEPS |= {"TRACK_COMPLETE", "TRACK_COMPLETION"}
    prior.phase_result = partial(phase_result, prior)
    return prior
