"""Prepare or run one independently reviewed first-Free Track proof."""

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import signal
import stat
import sys
import time
from types import ModuleType
import uuid

import protocol

SCRIPT = Path(__file__).resolve().parent
HERE = "scripts/sql-review/cloud-p0d-known-track-v1"
CHILD = HERE + "/child"
WORK = "scripts/sql-review/cloud-p0d-known-work-v1"
WORK_OWNER = f"{WORK}/run.py"
WORK_BRIDGE = f"{WORK}/node_session.py"
WORK_OWNER_SHA = "9f7df13672484604eda9aef25d0685934c0ff2e072ccc126fe0a3c77aeb58f3c"
WORK_BRIDGE_SHA = "13b060be1d6c3e1459bb836653a382996f9f5a7ebd02af6ab6b7625ddc9a668a"
EVIDENCE = "context/reconciliation/cloud-phase0-evidence/2026-11-27"
SOURCE_REVIEW = f"{EVIDENCE}/p0d-bounded-entry/first-free-track-application-review.json"
SOURCE_REVIEW_SHA = "705937ccf90047ee41acc64fa911374f365c1a18a919e2f2f7c14e9bf827e09b"
ENTRY_SOURCE = "features/track_subscription_entitlement/application/assign-default-free-track.ts"
PRIOR = {
    "customer": ("customer-1ce88caf", "f5d1e9db08fb6d8651a9b064bed8aad958e5bad509cbc7900abadd1e950b9d59",
                 "ACCEPT_EXACT_DISPOSABLE_KNOWN_CUSTOMER_MAIN", "EXACT_FINITE_KNOWN_CUSTOMER_MAIN_AND_OWNED_CLEANUP_VERIFIED",
                 "PASS_FINITE_KNOWN_CUSTOMER_MAIN_ONLY", 56),
    "work": ("work-d09e3bd8", "25b706e727eacf8304ce38dfafabd351875ae7a2ca8f4b2e2691d929d0ceabc8",
             "ACCEPT_EXACT_DISPOSABLE_KNOWN_WORK_LEASE_MECHANICS", "EXACT_FINITE_KNOWN_WORK_LEASE_MECHANICS_AND_OWNED_CLEANUP_VERIFIED",
             "PASS_FINITE_KNOWN_WORK_LEASE_MECHANICS_ONLY", 79),
}
AUTHORITY_FILES = ("AGENTS.md", "context/reconciliation/directives/cloud-phase0-standing-authority-2026-11-27.md",
                   "context/reconciliation/cloud-phase0-execution.md")
OPERATION_FILES = {"run.py", "protocol.py", "test_run.py", "README.md", "prepare_fixtures.py", "catalog-seed.sql",
                   "expected-grants.json", "observe.sql", "observe-grants.sql", "verify_observer.py"}
FIXTURE = "track-fixture.json"
FIXTURE_PINS = {
    f"{CHILD}/{FIXTURE}": "317c7ad3bc5066fd90cf24c809453663dcc25ac3281411651380d286470bc1cb",
    f"{HERE}/catalog-seed.sql": "aa22f064aac24dad24a6dea74f79b22ae5d87e7934e5b78f332eb12ee83ef545",
    f"{HERE}/expected-grants.json": "72ddac1c87429092ad661adc7bcf4dc122137f9fd01424c30a9c65e8ae17e7c9",
}
COMPILED = {
    "package.json", "server/platform/runtime/work-leases.js", "server/platform/persistence/owner-transaction.js",
    "server/platform/runtime/command-receipts.js", "server/platform/runtime/outbox.js",
    "features/customer_buyer_profile/application/resolve-customer-actor.js",
    "features/customer_buyer_profile/infrastructure/customer-repository.js",
    "features/track_subscription_entitlement/application/assign-default-free-track.js",
    "features/track_subscription_entitlement/infrastructure/track-enrollment-repository.js",
    "features/track_subscription_entitlement/infrastructure/track-enrollment-scope.js",
}
PACKET = "workinants.cloud-p0d-known-track-operation.v1"
SOURCE_SCHEMA = "workinants.cloud-p0d-known-track-source-review.v1"
LITERAL_SCHEMA = "workinants.cloud-p0d-known-track-literal-review.v1"
SOURCE_SCOPES = ["accepted_exact_customer_and_work_component_proofs", "committed_compiled_known_customer_work_free_track_chain",
                 "first_enrollment_same_live_lease_replay_late_rollback_original_retry_stale_rejection",
                 "separate_issuer_append_and_phase_closed_full42_native_full8"]
LITERAL_SCOPES = ["fresh_managed_daemon_pinned_pg17_image_and_exact_owned_absence",
                  "exact_packet_reviewed_source8_tools_compiled_child_and_fixture_bindings",
                  "restricted_app_worker_separate_issuer_protected_stdin_bounded_phase_protocol",
                  "sticky_failure_no_followup_sql_and_exact_owned_cleanup"]
PASS = "PASS_FINITE_KNOWN_TRACK_ENROLLMENT_REPLAY_ROLLBACK_RETRY_STALE_ONLY"
STAGE = "P0D_KNOWN_TRACK"
POST = STAGE + "_AFTER"
INPUT = STAGE + "_INPUTS_CHANGED"
ENTRY = STAGE + "_ENTRY_UNPROVEN"
COPY = STAGE + "_RUNTIME_COPY_UNCONFIRMED"
STATE = STAGE + "_STATE_UNCONFIRMED"
CLOSE = STAGE + "_BACKEND_CLOSURE_UNCONFIRMED"
CLOCK = STAGE + "_CLOCK_UNCONFIRMED"
STOP = STAGE + "_TYPED_NODE_STOP"
PARITY = STAGE + "_NATIVE_LEDGER_PARITY_UNCONFIRMED"
EXECUTE = "--execute-reviewed-cloud-p0d-known-track-v1"
AUTHOR = "/root/track_owner"
AUTHORS = {"/root", AUTHOR, "/root/track_node", "/root/track_fixture"}
REVIEWABLE_STATE = "HELD_PENDING_EXACT_KNOWN_TRACK_REVIEWS"
DRAFT_STATE = "SOURCE_DRAFT_NOT_RUN"
OBSERVER_CODES = {f"P0D_TRACK_{part}_UNCONFIRMED" for part in (
    "PHASE", "SCOPE_SHAPE", "GRANT_SHAPE", "FULL42_SHAPE", "FULL42_DELTA", "GRANT_PERSISTENCE", "GRANT_DELTA",
    "GRANT_BINDING", "WORK_IDENTITY", "WORK_CLOCK", "CUSTOMER_GROUP", "CUSTOMER_PERSISTENCE", "TRACK_GROUP",
    "TRACK_PERSISTENCE", "WORK_SCHEDULE", "WORK_CLAIM", "WORK_ATTACHMENT", "WORK_PERSISTENCE", "TRACK_LEASE",
    "TRACK_STALE", "TRACK_LIVE", "TRACK_ROLLBACK", "TRACK_RESULT", "SEED_OR_GRANT_COUNT", "BASELINE",
)}


def checkout(override, *, draft):
    if override is not None:
        if draft and override.is_absolute() and override.resolve(strict=True) == override:
            return override
    elif SCRIPT == SCRIPT.parents[2] / HERE:
        return SCRIPT.parents[2]
    raise ValueError(INPUT)


def bootstrap_read(root, name, digest):
    def identity(value):
        return (value.st_dev, value.st_ino, value.st_mode, value.st_uid, value.st_gid, value.st_nlink,
                value.st_size, value.st_mtime_ns, value.st_ctime_ns)

    path = root / name
    before = path.lstat()
    if path.resolve(strict=True) != path or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise ValueError(INPUT)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        opened = os.fstat(stream.fileno())
        raw = stream.read(128 * 1024 + 1)
        finished = os.fstat(stream.fileno())
    if (not identity(before) == identity(opened) == identity(finished) == identity(path.lstat()) or len(raw) != before.st_size
            or hashlib.sha256(raw).hexdigest() != digest):
        raise ValueError(INPUT)
    return raw


def load_exact_work(root):
    raw = bootstrap_read(root, WORK_BRIDGE, WORK_BRIDGE_SHA)
    original = ModuleType("_workinants_prior_work_pipe")
    original.__file__ = str(root / WORK_BRIDGE)
    exec(compile(raw, original.__file__, "exec", dont_inherit=True), original.__dict__)
    raw_owner = bootstrap_read(root, WORK_OWNER, WORK_OWNER_SHA)
    work = ModuleType("_workinants_prior_known_work")
    work.__file__ = str(root / WORK_OWNER)
    existing = sys.modules.get("node_session")
    sys.modules["node_session"] = original
    try:
        exec(compile(raw_owner, work.__file__, "exec", dont_inherit=True), work.__dict__)
    finally:
        if existing is None:
            del sys.modules["node_session"]
        else:
            sys.modules["node_session"] = existing
    replacements = {
        b'REMOTE = "/run/wa-f0-known-work"': b'REMOTE = "/run/wa-f0-known-track"',
        b'ENTRY = "known-work-child.mjs"': b'ENTRY = "known-track-child.mjs"',
        b'LOGIN = "known_work_node"': b'LOGIN = "known_track_node"',
        b'"WA_P0D_WORK_ACK|"': b'"WA_P0D_TRACK_ACK|"',
        b'observed if type(observed) is str and observed in CODES else BRIDGE':
            b'observed if type(observed) is str and observed in CODES | {validation.VALIDATION} else BRIDGE',
    }
    if any(raw.count(old) != 1 for old in replacements):
        raise ValueError(INPUT)
    for old, new in replacements.items():
        raw = raw.replace(old, new)
    bridge = ModuleType("_workinants_known_track_pipe")
    bridge.__file__ = str(root / WORK_BRIDGE)
    exec(compile(raw, bridge.__file__, "exec", dont_inherit=True), bridge.__dict__)
    bridge.CODES.add(protocol.VALIDATION)
    return work, bridge


def record_prior(root, packet, blobs, S):
    output, verified = {}, {}
    history_manifest = "prisma/local-f0-runtime-lease-history-v1/history-manifest.json"
    for kind, (leaf, pin, accepted, closed, passed, count) in PRIOR.items():
        prefix = f"{EVIDENCE}/{leaf}"
        name = f"{prefix}/acceptance.json"
        raw = S.pinned(root, name, pin)
        accepted_record = S.unique_json(raw)
        files = accepted_record["file_sha256"]
        S.require(accepted_record["schema"] == f"workinants.cloud-p0d-known-{kind}-acceptance.v1"
                  and accepted_record["decision"] == accepted and accepted_record["posture"] == "D"
                  and type(accepted_record["assertion_promotions"]) is int and accepted_record["assertion_promotions"] == 0
                  and type(accepted_record["operator_exit_code"]) is int and accepted_record["operator_exit_code"] == 0
                  and accepted_record["cleanup_verified"] is True and accepted_record["integrated_runtime_qualified"] is False
                  and accepted_record[f"known_{kind}"]["status"] == passed and len(files) == count, INPUT)
        critical = {"independent-closure.json": accepted_record["independent_closure_sha256"],
                    "operation.json": accepted_record["packet_sha256"],
                    "evidence/run-evidence.json": accepted_record["outer_evidence_sha256"]}
        S.require(all(files.get(path) == digest for path, digest in critical.items()), INPUT)
        captured = {f"{prefix}/{path}": S.pinned(root, f"{prefix}/{path}", digest) for path, digest in files.items()}
        op, closure, exit_record = (S.unique_json(captured[f"{prefix}/{path}"])
                                    for path in ("operation.json", "independent-closure.json", "operation-exit.json"))
        prior_source = {"commit": accepted_record["source_commit"], "tree": accepted_record["source_tree"]}
        S.require(closure["schema"] == f"workinants.cloud-p0d-known-{kind}-independent-closure.v1"
                  and closure["decision"] == closed
                  and (("first_reported_failure" in closure and closure["first_reported_failure"] is None)
                       if kind == "customer" else "first_reported_failure" not in closure)
                  and closure["cleanup_verified"] is True and closure["evidence_complete"] is True
                  and closure["operator_exit_code"] == exit_record["exit_code"] == 0
                  and closure["outer_status"] == exit_record["stdout_status"] == "PASS_MACHINERY_SUBSET_ONLY"
                  and exit_record["node_status"] == passed and exit_record["first_reported_failure"] is None
                  and exit_record["method"] == "ACTUAL_OPERATING_PROCESS_EXIT" and exit_record["evidence_complete"] is True
                  and exit_record["packet_sha256"] == critical["operation.json"]
                  and exit_record["outer_evidence_sha256"] == critical["evidence/run-evidence.json"]
                  and closure["operator_exit_receipt_sha256"] == files["operation-exit.json"]
                  and closure["container_id"] == accepted_record["container_id"]
                  and closure["volume_created_at"] == accepted_record["volume_created_at"]
                  and closure["source_commit"] == exit_record["source_commit"] == prior_source["commit"]
                  and closure["source_tree"] == prior_source["tree"] and op["source"] == prior_source
                  and all(closure[key] == accepted_record[key] for key in ("native_and_full8_ledger", "scope", f"known_{kind}"))
                  and accepted_record["run_id"] == op["run_id"] == closure["run_id"] == exit_record["run_id"] != packet["run_id"]
                  and op["target"] == closure["target"] and all(op["target"][key] != packet["target"][key]
                      for key in ("container_name", "volume_name"))
                  and op["daemon"] == closure["daemon"] == packet["daemon"] and op["image"] == closure["image"] == packet["image"]
                  and op["tools"]["sha256"] == packet["tools"]["sha256"]
                  and set(op["source8"]) == set(packet["source8"]) and history_manifest in op["source8"]
                  and all(digest == packet["source8"][path] for path, digest in op["source8"].items() if path != history_manifest), INPUT)
        # The immutable migration bytes are shared; each run owns its generated history manifest.
        verified.update(captured)
        blobs[name] = raw
        for path in (*critical, "operation-exit.json"):
            blobs[f"{prefix}/{path}"] = captured[f"{prefix}/{path}"]
        output[kind] = {"path": name, "sha256": pin, "all_artifacts_sha256": S.aggregate(files), "verified_artifacts": count,
                        "run_id": op["run_id"], "source": prior_source, "cleanup_sha256": critical["independent-closure.json"],
                        "reviewer": accepted_record["reviewer"], "container_id": accepted_record["container_id"]}
    return output, verified


def capture_child(root, blobs, work, bridge, packet, manifest, S):
    name = f"{CHILD}/manifest.json"
    raw = S.read(SCRIPT / "child/manifest.json", 128 * 1024)
    child = S.unique_json(raw)
    work.store(blobs, name, raw, S)
    source_review = S.pinned(root, SOURCE_REVIEW, SOURCE_REVIEW_SHA)
    review = S.unique_json(source_review)
    work.store(blobs, SOURCE_REVIEW, source_review, S)
    S.require(review["decision"] == "APPROVE_UNWIRED_SOURCE_ONLY" and review["operation_authority"] is False
              and review["runtime"] == "NOT_RUN" and review["posture"] == "D" and ENTRY_SOURCE in review["source_files_sha256"], INPUT)
    tools = manifest["tools"]["files_sha256"]
    driver = {name: digest for name, digest in tools.items() if name.startswith("node_modules/postgres/")}
    S.require(child["schema"] == "workinants.p0d-known-track-child-source-manifest.v1" and child["author"] == "/root/track_node"
              and child["execution"] == "NOT_RUN" and child["posture"] == "D"
              and type(child["assertion_promotions"]) is int and child["assertion_promotions"] == 0
              and child["compiled"]["version"] == "5.9.3" and set(child["compiled"]["files"]) == COMPILED
              and len(driver) == 37
              and S.aggregate(driver) == packet["known_work"]["driver_sha256"]
              and child["rehearsal_tool_archive_sha256"] == packet["tools"]["sha256"]
              and child["node"]["sha256"] == tools["node/bin/node"], INPUT)
    source_pins = child["source_pins"]
    prior_manifest = S.unique_json(blobs[f"{WORK}/child/manifest.json"])
    compiler_sources = {"node_modules/typescript/lib/typescript.js", "node_modules/typescript/package.json"}
    compiled_sources = {path.removesuffix(".js") + ".ts" for path in COMPILED - {"package.json"}}
    S.require({"package-lock.json", *compiler_sources, *compiled_sources, *review["source_files_sha256"]} <= source_pins.keys()
              and child["node"] == prior_manifest["node"]
              and child["compiled"]["compiler_sha256"] == prior_manifest["compiled"]["compiler_sha256"]
              == source_pins["node_modules/typescript/lib/typescript.js"]
              and child["support_files"]["emit.cjs"] == prior_manifest["support_files"]["emit.cjs"], INPUT)
    for source, pin in source_pins.items():
        data = S.pinned(root, source, pin)
        if not source.startswith("node_modules/"):
            work.store(blobs, source, data, S)
    S.require(all(source_pins[path] == pin for path, pin in review["source_files_sha256"].items()), INPUT)
    runtime = {bridge.ENTRY: child["child"], FIXTURE: child["track_fixture"],
               **{f"compiled/{path}": value for path, value in child["compiled"]["files"].items()}}
    S.require(runtime == child["runtime_files"] and set(child["support_files"]) == {"emit.cjs", "prepare.py", "test-child.mjs"}, INPUT)
    for path, pin in {**runtime, **child["support_files"]}.items():
        S.require(S.valid_name(path), INPUT)
        stored = work.logical_path(path)
        data = S.read(SCRIPT / "child" / stored, 128 * 1024)
        S.require(pin == {"bytes": len(data), "sha256": S.sha(data)} and type(pin["bytes"]) is int, INPUT)
        work.store(blobs, f"{CHILD}/{stored}", data, S)
    return {"child_manifest_sha256": S.sha(raw), "entry_sha256": source_pins[ENTRY_SOURCE], "runtime_files": runtime,
            "node_sha256": child["node"]["sha256"], "driver_members": driver, "driver_sha256": S.aggregate(driver)}


def compose(root, archive, run_id, *, draft):
    work, bridge = load_exact_work(root)
    old, smoke, renewal, modules, _ = work.compose(root, archive, run_id, draft=True)
    _, packet, blobs, inner, manifest, nested, source8, bundle = old
    basis, _, _ = modules
    S, P = basis.S, basis.P
    S.require(S.sha(blobs[WORK_OWNER]) == WORK_OWNER_SHA and S.sha(blobs[WORK_BRIDGE]) == WORK_BRIDGE_SHA, INPUT)
    for name in AUTHORITY_FILES:
        work.store(blobs, name, S.read(root / name, 512 * 1024), S)
    for leaf in OPERATION_FILES:
        work.store(blobs, f"{HERE}/{leaf}", S.read(SCRIPT / leaf, 256 * 1024), S)
    child = capture_child(root, blobs, work, bridge, packet, manifest, S)
    builder_path = f"{HERE}/prepare_fixtures.py"
    builder = S.module(root, builder_path, blobs[builder_path])
    for path, digest in builder.INPUTS.items():
        work.store(blobs, path, S.pinned(root, path, digest), S)
    reproduced = builder.build(root)
    S.require(reproduced.keys() == {Path(path).name for path in FIXTURE_PINS}
              and all(S.sha(blobs[path]) == digest and reproduced[Path(path).name] == blobs[path]
                      for path, digest in FIXTURE_PINS.items()), INPUT)
    prior, prior_blobs = record_prior(root, packet, blobs, S)
    source = None if draft else S.verify_committed(root, blobs)
    if source is not None:
        S.verify_committed(root, prior_blobs, expected=source)
    observer = S.module(root, f"{HERE}/verify_observer.py", blobs[f"{HERE}/verify_observer.py"])
    S.require(observer.PHASES == ("UNBORN", "SEEDED", *protocol.PHASES), INPUT)
    previous = packet.pop("known_work")
    directory = P.SCRATCH / f"wa-cloud-p0d-known-track-{run_id}"
    pins = {name: S.sha(data) for name, data in blobs.items()}
    packet.update(schema=PACKET, source=source, status=DRAFT_STATE if draft else REVIEWABLE_STATE,
                  source_pins=pins, source_aggregate_sha256=S.aggregate(pins), nested_manifest=P.bind(directory / "run-manifest.json", nested),
                  archive=P.bind(directory / "source8.tar", bundle), known_track={**child, "status": "NOT_RUN", "prior": prior,
                      "prior_owner": previous["prior_owner"], "source_review_sha256": SOURCE_REVIEW_SHA, "phases": list(protocol.PHASES),
                      "node_roles": ["wa_app_runtime", "wa_worker", "wa_context_issuer"], "lease_ms": protocol.LEASE_MS,
                      "node_session_seconds": bridge.SESSION_SECONDS, "bounded_scope_only": True, "step20_active": False})
    return (directory, packet, blobs, inner, manifest, nested, source8, bundle), (work, bridge, observer, smoke, renewal, modules)


def make_packet(root, archive, *, draft):
    prepared, extras = compose(root, archive, str(uuid.uuid4()), draft=draft)
    directory, packet, _, _, _, nested, source8, bundle = prepared
    basis = extras[-1][0]
    P, S = basis.P, basis.S
    directory.mkdir(mode=0o700)
    P.private_path(directory, file=False)
    for name, raw in (("run-manifest.json", nested), ("source8.tar", bundle)):
        P.write_new(directory / name, raw)
    P.write_source(directory / "source8", source8)
    raw = S.encode(packet)
    P.write_new(directory / "operation.json", raw)
    return {"packet": str(directory / "operation.json"), "sha256": S.sha(raw), "sources": len(packet["source_pins"]),
            "runtime": "NOT_RUN", "state": packet["status"]}


def read_closed(root, path, *, draft):
    work, _ = load_exact_work(root)
    _, (basis, _, _) = work.load_smoke(root).mechanism()
    P, S = basis.P, basis.S
    P.private_path(path.parent, file=False)
    raw = S.read(P.private_path(path, file=True))
    packet = S.unique_json(raw)
    S.require(packet["schema"] == PACKET and packet["status"] == (DRAFT_STATE if draft else REVIEWABLE_STATE), INPUT)
    prepared, extras = compose(root, Path(packet["tools"]["path"]), packet["run_id"], draft=draft)
    directory, expected, _, _, _, nested, source8, bundle = prepared
    S.require(path == directory / "operation.json" and raw == S.encode(expected), INPUT)
    extras[-1][1].compare_source8(directory, nested, source8, bundle)
    return prepared, extras, raw


def bindings(packet, raw, plan):
    track = packet["known_track"]
    return {**plan.review_bindings(packet, raw), "prior_customer_acceptance_sha256": track["prior"]["customer"]["sha256"],
            "prior_work_acceptance_sha256": track["prior"]["work"]["sha256"], "entry_sha256": track["entry_sha256"],
            "child_manifest_sha256": track["child_manifest_sha256"], "node_sha256": track["node_sha256"],
            "driver_sha256": track["driver_sha256"], "runtime_files": track["runtime_files"]}


def reviews(directory, packet, raw, modules):
    basis, plan, _ = modules
    details = bindings(packet, raw, plan)
    source, source_sha = basis.P.read_review(directory / "source-review.json", schema=SOURCE_SCHEMA, bindings=details, scopes=SOURCE_SCOPES)
    literal_details = {**details, "source_review_sha256": source_sha, "daemon": packet["daemon"],
                       "image": packet["image"], "target": packet["target"]}
    literal, literal_sha = basis.P.read_review(directory / "literal-review.json", schema=LITERAL_SCHEMA,
        bindings=literal_details, scopes=LITERAL_SCOPES)
    basis.S.require(source["source_author"] == literal["source_author"] == AUTHOR
                    and source["reviewer"] not in AUTHORS and literal["reviewer"] not in AUTHORS, INPUT)
    return {"source": source_sha, "literal": literal_sha, "source_reviewer": source["reviewer"], "literal_reviewer": literal["reviewer"]}


def phase_file(phase, kind):
    return f"known-track-{phase.lower().replace('_', '-')}-{kind}.json"


def clock_only(scope):
    """Remove only server time and the live flags it can change on already committed rows."""
    stable = {**scope}
    del stable["server_ms"]
    stable["cases"] = {case: {**proof, "work": {k: v for k, v in proof["work"].items() if k != "live"}}
                        if proof["work"] is not None else proof for case, proof in scope["cases"].items()}
    return stable


def owner_type(root, extras):
    work, bridge, observer, smoke, renewal, modules = extras
    basis, _, two = modules
    S = basis.S
    phases = protocol.PHASES

    class Owner(work.owner_type(root, smoke, renewal, modules, protocol)):
        def configure_program(self):
            two.Owner.configure_program(self)
            self.active_node = None
            self.report.update(schema="workinants.cloud-p0d-known-track-run-evidence.v1", known_track={
                "status": "NOT_RUN", "phases": {phase: {"status": "NOT_RUN"} for phase in phases},
                "checkpoints": {}, "closure_probes": {}, "prior": self.operation["known_track"]["prior"],
                "integrated_runtime_qualified": False, "bounded_track_path_observed": False,
                "step20_active": False, "assertion_promotions": 0})
            p = self.program
            p.SAFE_FAILURE_CODES |= ({INPUT, ENTRY, COPY, STATE, CLOSE, CLOCK, STOP, PARITY}
                                     | smoke.CODES | bridge.CODES | OBSERVER_CODES)
            stages = {STAGE, f"NATIVE_{POST}", f"LEDGER_{POST}", "LEDGER_FINGERPRINT_known-track-after", f"{STAGE}_FIXTURE"}
            stages |= {f"{STAGE}_{phase}{suffix}" for phase in ("UNBORN", "SEEDED", *phases) for suffix in ("", "_NODE", "_CLOCK")}
            p.SAFE_FAILURE_STAGES |= stages | {name + "_CLOSED" for name in stages}
            emit = p.event

            def event(stage, status, **safe):
                emit(stage, status, **safe)
                if (stage, status) == renewal.SEAM:
                    self.report["known_track"]["status"] = "IN_PROGRESS"
                    self.stage(STAGE)
                    try:
                        self.run_child()
                    except BaseException:
                        self.report["known_track"]["status"] = "STOPPED"
                        raise

            p.event = event

        @contextmanager
        def closed(self, stage):
            name = f"{stage}_CLOSED"
            before = len(self.report.get("backend_closures", []))
            completed = False
            try:
                with self.program._RequiredSafetyBoundary("CLOSE", self.name, name):
                    yield
                completed = True
            finally:
                expected = {"stage": name, "scope": "ALL_DATABASES_ALL_ROLES_ALL_TAGS", "observation_completed": True,
                            "counts_valid": True, "migrator_zero": True, "other_clients_zero": True,
                            "all_other_client_backends_absent": True}
                new = [row for row in self.report.get("backend_closures", [])[before:] if row["stage"] == name]
                probes = self.report["known_track"]["closure_probes"].setdefault(stage, [])
                probes.append(new == [expected])
                if not probes[-1]:
                    self.sticky()
                    if completed:
                        raise S.Held(CLOSE)

        def runtime_sources(self):
            track = self.operation["known_track"]
            cid, remote = self.resources.cid, bridge.REMOTE
            runtime = {f"{remote}/{leaf}": info for leaf, info in track["runtime_files"].items()}
            directories = {str(parent) for path in runtime for parent in PurePosixPath(path).parents if str(parent) not in ("/", "/run")}
            for path in sorted(directories, key=lambda name: (name.count("/"), name)):
                reply = self.exact_container_exec("--user", "0", cid, "/usr/bin/mkdir", "-m", "0755", "--", path)
                S.require(reply.stdout == b"", COPY)
            for leaf in sorted(track["runtime_files"]):
                reply = self.exact_container_exec("-i", "--user", "0", cid, "/bin/sh", "-ceu", smoke.COPY,
                    "wa-copy-known-track", f"{remote}/{leaf}", input=self.blobs[f"{CHILD}/{work.logical_path(leaf)}"])
                S.require(reply.stdout == b"", COPY)
            result = self.exact_container_exec("--user", "0", cid, "/usr/bin/find", remote, "-xdev", "-printf", two.TREE_FORMAT)
            layout = two.validate_inventory(result.stdout, {path: (info["bytes"], "444") for path, info in runtime.items()})
            hashes = {path: info["sha256"] for path, info in runtime.items()}
            hashes.update({f"/run/wa-f0-tools/{leaf}": digest for leaf, digest in track["driver_members"].items()})
            hashes[bridge.NODE] = track["node_sha256"]
            result = self.exact_container_exec("--user", "0", cid, "/usr/bin/sha256sum", "--", *sorted(hashes))
            S.require(result.stdout == "".join(f"{hashes[path]}  {path}\n" for path in sorted(hashes)).encode(), COPY)
            return {**layout, "node_verified": True, "driver_members": 37}

        def observe(self, phase, tables, previous, fixture, grants_expected, node=None, before_ms=None):
            name = f"{STAGE}_{phase}"
            self.stage(name)
            with self.closed(name):
                values = self.closed_record(work.FULL42)
                raw_scope = self.closed_record(f"{HERE}/observe.sql")
                raw_grants = self.closed_record(f"{HERE}/observe-grants.sql")
            readback = {"full42_sha256": S.sha(S.encode(values)), "scope_sha256": S.sha(S.encode(raw_scope)),
                        "grants_sha256": S.sha(S.encode(raw_grants))}
            try:
                work.full42(values, tables, S)
                readback["full42"] = values
            except S.Held:
                pass
            for key, read, raw in (("scope", observer.read_scope, raw_scope), ("grants", observer.read_grants, raw_grants)):
                try:
                    readback[key] = read(raw)
                except (ValueError, S.Held) as error:
                    readback[f"{key}_refusal"] = str(error) if str(error) in OBSERVER_CODES else STATE
            checkpoints = self.report["known_track"]["checkpoints"]
            checkpoints[phase] = {"readback": self.program.write_safe(phase_file(phase, "readback"), readback)}
            self.program.save()
            S.require({"full42", "scope", "grants"} <= readback.keys(), STATE)
            current = {key: readback[key] for key in ("full42", "scope", "grants")}
            scoped, grants = current["scope"], current["grants"]
            try:
                observer.pair_expected(scoped, grants, values, previous, phase, node, fixture, grants_expected, tables)
            except (ValueError, S.Held) as error:
                raise S.Held(str(error) if str(error) in OBSERVER_CODES else STATE) from None
            S.require((previous is None or scoped["server_ms"] >= previous["scope"]["server_ms"])
                      and (before_ms is None or scoped["server_ms"] >= before_ms), CLOCK)
            if phase in protocol.TRACK_PHASES:
                case = "primary" if phase in {"ENROLL", "REPLAY", "STALE"} else "rollback"
                old_work = previous["scope"]["cases"][case]["work"]
                if phase == "STALE":
                    S.require(old_work["deadline_ms"] <= before_ms <= scoped["server_ms"], CLOCK)
                else:
                    S.require(before_ms <= node["track"]["live_work_at_ms"] <= scoped["server_ms"]
                              and node["track"]["live_work_at_ms"] < old_work["deadline_ms"], CLOCK)
            checkpoints[phase]["observation"] = self.program.write_safe(phase_file(phase, "observation"), current)
            self.program.save()
            return current

        def clock(self, phase, current):
            name = f"{STAGE}_{phase}_CLOCK"
            self.stage(name)
            old_scope = current["scope"]
            state = self.report["known_track"]["phases"][phase]
            samples = []
            state["db_clock_samples"] = samples

            def sample():
                with self.closed(name):
                    raw = self.closed_record(f"{HERE}/observe.sql")
                try:
                    measured = observer.read_scope(raw)
                except (ValueError, S.Held):
                    self.program.save()
                    raise S.Held(CLOCK) from None
                samples.append(measured["server_ms"])
                self.program.save()
                S.require(measured["restricted_clients"] == 0 and clock_only(measured) == clock_only(old_scope)
                          and measured["server_ms"] >= old_scope["server_ms"], CLOCK)
                return measured

            measured = sample()
            server = measured["server_ms"]
            case = "primary" if phase in {"CLAIM", "ENROLL", "REPLAY", "STALE"} else "rollback"
            work_row = measured["cases"][case]["work"]
            if phase == "STALE":
                remaining = work_row["deadline_ms"] - server
                S.require(remaining <= protocol.LEASE_MS and work_row["live"] is (remaining > 0), CLOCK)
                if remaining > 0:
                    delay = (remaining + 250) / 1000
                    self.active_node.limit(delay + 1)
                    time.sleep(delay)
                    measured = sample()
                    server = measured["server_ms"]
                    work_row = measured["cases"][case]["work"]
                S.require(server >= work_row["deadline_ms"] and server >= samples[0] and work_row["live"] is False, CLOCK)
            elif phase in protocol.LIVE_PHASES:
                S.require(work_row["live"] is True and work_row["deadline_ms"] - server >= 2000, CLOCK)
            else:
                S.require(work_row["state"] == "pending" and work_row["deadline_ms"] is None and work_row["live"] is False, CLOCK)
            return server

        def invoke(self, session, phase, payload, server_ms):
            stage = f"{STAGE}_{phase}_NODE"
            self.stage(stage)
            state = self.report["known_track"]["phases"][phase]
            state["status"] = "DISPATCH_PENDING"
            self.program.save()
            with self.closed(stage):
                result = session.advance(phase, payload, server_ms)
                stopped = result["status"] == "STOPPED"
                if stopped:
                    if result["outcome_unconfirmed"] or not result["pools_closed"]:
                        self.sticky()
                    self.program._required_safety_first_exception(S.Held(STOP), stage)
                    state["status"] = "CHILD_TERMINAL_STOP"
                elif phase == "FINISH":
                    state["status"] = "CHILD_TERMINAL_PASS_PENDING_OBSERVATION"
                else:
                    state["status"] = "ACKNOWLEDGED_PENDING_OBSERVATION"
                state["node"] = self.program.write_safe(phase_file(phase, "node"), result)
                self.program.save()
                S.require(not stopped, STOP)
            return result

        def setup(self, native):
            stage = f"{STAGE}_FIXTURE"
            self.stage(stage)
            with self.closed(stage):
                S.require(self.closed_sql(smoke.IDENTITY_SEED) == ""
                          and self.closed_record(work.IDENTITY_SQL) == {"users": 2, "coherent": True}, STATE)
                response = self.command(self.psql_args(self.name, "wa_identity_service_authority"), self.blobs[work.SERVICE].decode())
                S.require(type(response.returncode) is int and response.returncode == 0 and response.stdout == "" and response.stderr == "", STATE)
                S.require(self.closed_sql(f"{HERE}/catalog-seed.sql") == "", STATE)
            after = self.program.collect_native(self.name, f"NATIVE_{POST}", "known-track-native-after-seed.json")
            S.require(after == native, PARITY)

        def run_child(self):
            p = self.program
            state = self.report["known_track"]
            migrations = self.report["migration_results"]
            S.require(renewal.native_gate(self.report["native_results"]) and migrations[-1]["no_pending_message_observed"] is True
                      and not self.transport.unknown and self.report["targets"][self.name]["finalization"] == "PASS"
                      and p.STATE.get("activated") is True, ENTRY)
            target = self.observed_target()
            S.require(target["container_id"] == self.resources.cid and target["network"] == "none" and target["published_ports"] is False, ENTRY)
            native = self.artifact("noop-native-before.json")
            old_ledger = self.artifact("noop-ledger-observation.json")
            old_rows = self.artifact("initial-after-noop-fingerprints.json")
            state["runtime_readback"] = self.runtime_sources()
            tables = S.unique_json(self.blobs[work.APP_FIXTURE])["setup_expected_counts"]
            fixture = S.unique_json(self.blobs[f"{CHILD}/{FIXTURE}"])
            grants = S.unique_json(self.blobs[f"{HERE}/expected-grants.json"])
            current = self.observe("UNBORN", tables, None, fixture, grants)
            self.setup(native)
            current = self.observe("SEEDED", tables, current, fixture, grants)
            self.stage(f"{STAGE}_INIT_NODE")
            session = bridge.session_type(self.blobs[bridge.APP_PIPE], root, S, protocol)(self)
            self.active_node = session
            try:
                passwords = p.passwords[self.name]
                credentials = {label: passwords[role] for label, role in
                               (("app", "wa_app_runtime"), ("worker", "wa_worker"), ("issuer", "wa_context_issuer"))}
                S.require(len(set(credentials.values())) == 3 and all(protocol.digest(value) for value in credentials.values()), ENTRY)
                first_result = None
                for phase in phases:
                    before_ms = self.clock(phase, current) if phase in protocol.CLOCK_PHASES | protocol.LIVE_PHASES else None
                    server_ms = before_ms if phase in protocol.CLOCK_PHASES else None
                    payload = ((json.dumps({"phase": "INIT", **credentials}, separators=(",", ":")) + "\n").encode()
                               if phase == "INIT" else protocol.phase_message(phase, server_ms))
                    response = self.invoke(session, phase, payload, server_ms)
                    current = self.observe(phase, tables, current, fixture, grants, response, before_ms)
                    if phase == "ENROLL":
                        first_result = response["track"]["result_sha256"]
                    elif phase == "REPLAY":
                        S.require(response["track"]["result_sha256"] == first_result, STATE)
                        state["same_live_lease_original_result_sha256"] = first_result
                    state["phases"][phase]["status"] = "PASS"
                    p.save()
                S.require(session.closed and session.index == len(phases) and not self.transport.unknown, CLOSE)
            except BaseException as error:
                p._required_safety_first_exception(error, self.report["stage"])
                try:
                    session.terminate_unconfirmed()
                except BaseException:
                    pass
                raise
            finally:
                self.active_node = None
            before = p.collect_native(self.name, f"NATIVE_{POST}", "known-track-native-after.json")
            registration, ledger = p.ledger_observation(migrations[0], POST)
            after = p.collect_native(self.name, f"NATIVE_{POST}", "known-track-native-after-ledger.json")
            comparisons, evidence = p.compare_ledger(registration, ledger, after)
            fingerprints = p.fingerprints("known-track-after")
            full8 = p.CATALOG["two"].compare_noop(old_rows, fingerprints)
            S.require(before == after == native and ledger == old_ledger and len(comparisons["checks"]) == 22
                      and full8["all_eight_columns_unchanged"] is True and full8["history_count"] == 2, PARITY)
            state.update(status=PASS, container_id=self.resources.cid, volume_created_at=self.resources.volume_birth,
                         post_ledger=p.write_safe("known-track-ledger.json", evidence), full8=full8, native_sha256=p.digest(after),
                         bounded_track_path_observed=True)
            p.event(STAGE, PASS)

        def postchecks(self):
            prepared, checked, raw = read_closed(root, self.directory / "operation.json", draft=False)
            S.require(raw == self.raw and prepared[1] == self.operation
                      and reviews(self.directory, self.operation, raw, checked[-1]) == self.reviews, INPUT)
            if self.report["status"] == "PASS_MACHINERY_SUBSET_ONLY":
                state = self.report["known_track"]
                S.require(state["status"] == PASS and all(row["status"] == "PASS" for row in state["phases"].values())
                          and not self.transport.unknown, CLOSE)
            self.report["immutable_source_postcheck"] = "PASS"
            if self.transport.unknown:
                self.report["postcheck_remote_uncertainty_retained"] = True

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
        root = checkout(getattr(args, "draft_checkout", None), draft=draft)
        if args.operation == "prepare":
            print(json.dumps(make_packet(root, args.tool_archive, draft=draft)))
            return 0
        if args.operation == "execute" and not args.approved:
            raise ValueError(STAGE + "_EXPLICIT_EXECUTION_REQUIRED")
        prepared, extras, raw = read_closed(root, args.packet, draft=draft)
        directory, packet = prepared[:2]
        modules = extras[-1]
        basis, _, two = modules
        if args.operation == "verify":
            print(basis.S.encode({"sha256": basis.S.sha(raw), "runtime": "NOT_RUN", "state": "HELD_VERIFIED"}).decode(), end="")
            return 0
        approved = reviews(directory, packet, raw, modules)
        os.umask(0o077)
        basis.P.write_new(directory / "attempt.json", basis.S.encode({"run_id": packet["run_id"],
                          "packet_sha256": basis.S.sha(raw), "reviews": approved}))
        signal.signal(signal.SIGTERM, two.interrupt)
        signal.signal(signal.SIGHUP, two.interrupt)
        return owner_type(root, extras)(prepared, raw, approved).run()
    except BaseException as error:
        code = getattr(error, "code", str(error))
        print(code if type(code) is str and re.fullmatch(r"[A-Z0-9_]{1,100}", code) else f"{STAGE}_HELD")
        return 1


if __name__ == "__main__":
    sys.exit(main())
