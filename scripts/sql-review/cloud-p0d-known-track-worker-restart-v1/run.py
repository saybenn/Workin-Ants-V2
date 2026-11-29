"""Prepare a separately reviewed known Work and controlled worker replacement proof."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import signal
import stat
import sys
from types import ModuleType
import uuid

import variant


SCRIPT = Path(__file__).resolve().parent
HERE = "scripts/sql-review/cloud-p0d-known-track-worker-restart-v1"
CHILD = f"{HERE}/child"
PRIOR = "scripts/sql-review/cloud-p0d-known-track-recovery-v1"
PRIOR_PINS = {
    "run.py": "ba7cff616163aeb8872f807ab8b3d6ac03d877fd4f860659ef0af5502f2533fb",
    "recovery_protocol.py": "3364fde057f71ace028b00279ae5c5221f1f3ada264de544ce76a8359219f112",
    "verify_recovery.py": "6f852a5ab0c32719a1a571bbbe33d604ffbbd58ddd3cdc708f22739a870da686",
    "child/test-child.mjs.txt": variant.TEST_SHA,
}
ACCEPTED = "context/reconciliation/cloud-phase0-evidence/2026-11-27"
PRIOR_RUNS = {
    "higher_fence": ("track-recovery-e2d7e2d0", "7f79b19f551be51b099da59d3560f34181765a575cf3a659b56327abfa1cfb35",
                     "EXACT_FINITE_KNOWN_TRACK_HIGHER_FENCE_COMPLETION_AND_OWNED_CLEANUP_VERIFIED", 79),
    "withheld_ack": ("track-ack-140a0f39", "f2f92b0e67eb28191c83efa6774ac778a530d34252934ed816576615d438985a",
                     "EXACT_KNOWN_TRACK_WITHHELD_COMMIT_ACK_LIVE_REPLAY_AND_CLEANUP_VERIFIED", 70),
}
FILES = ("README.md", "run.py", "variant.py", "test_run.py")
PACKET = "workinants.cloud-p0d-known-track-worker-restart-operation.v1"
SOURCE_SCHEMA = "workinants.cloud-p0d-known-track-worker-restart-source-review.v1"
LITERAL_SCHEMA = "workinants.cloud-p0d-known-track-worker-restart-literal-review.v1"
SOURCE_SCOPES = [
    "exact_accepted_source8_track_customer_and_work",
    "actual_first_worker_exit_and_confirmed_db_expiry_before_second_start",
    "same_known_fixture_and_approved_track_higher_fence_completion",
    "no_old_lease_credential_or_new_authority",
]
LITERAL_SCOPES = [
    "exact_fresh_disposable_target_and_prior_owned_absence",
    "pinned_postgresql_node_driver_and_source8",
    "restricted_logins_and_separate_issuer_protected_stdin",
    "bounded_transports_processes_and_exact_cleanup",
]
AUTHOR = "/root/known_worker_restart_source"
EXECUTE = "--execute-reviewed-cloud-p0d-known-track-worker-restart-v1"
STAGE = "P0D_KNOWN_TRACK_WORKER_RESTART"
INPUT = f"{STAGE}_INPUTS_CHANGED"
PASS = "PASS_FINITE_KNOWN_TRACK_WORKER_PROCESS_REPLACEMENT_ONLY"
DRAFT = "SOURCE_DRAFT_NOT_RUN"
HELD = "HELD_PENDING_KNOWN_TRACK_WORKER_RESTART_REVIEWS"


def checkout(override, *, draft):
    if override is not None and draft and override.is_absolute() and override.resolve(strict=True) == override:
        return override
    if override is None and SCRIPT == SCRIPT.parents[2] / HERE:
        return SCRIPT.parents[2]
    raise ValueError(INPUT)


def read_pinned(path, expected):
    def identity(info):
        return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
                info.st_size, info.st_mtime_ns, info.st_ctime_ns)

    before = path.lstat()
    if path.resolve(strict=True) != path or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise ValueError(INPUT)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        opened = os.fstat(stream.fileno())
        raw = stream.read(128 * 1024 + 1)
        after = os.fstat(stream.fileno())
    if (not identity(before) == identity(opened) == identity(after) == identity(path.lstat())
            or len(raw) != before.st_size or sha256(raw).hexdigest() != expected):
        raise ValueError(INPUT)
    return raw


def predecessor(root):
    original = {}
    for leaf in ("recovery_protocol", "verify_recovery", "run"):
        path = root / PRIOR / f"{leaf}.py"
        raw = read_pinned(path, PRIOR_PINS[path.name])
        loaded = ModuleType(f"_workinants_restart_prior_{leaf}")
        loaded.__file__ = str(path)
        names = ("recovery_protocol", "verify_recovery") if leaf == "run" else ()
        prior_imports = {name: sys.modules.get(name) for name in names}
        for name in names:
            sys.modules[name] = original[name]
        try:
            exec(compile(raw, loaded.__file__, "exec", dont_inherit=True), loaded.__dict__)
        finally:
            for name, previous in prior_imports.items():
                if previous is None:
                    del sys.modules[name]
                else:
                    sys.modules[name] = previous
        original[leaf] = loaded
    return original["run"]


def accepted_runs(root, packet, S):
    snapshots, source, archive = {}, {}, {}
    for kind, (leaf, digest, decision, count) in PRIOR_RUNS.items():
        prefix = f"{ACCEPTED}/{leaf}"
        acceptance_path = f"{prefix}/acceptance.json"
        accepted_raw = S.pinned(root, acceptance_path, digest)
        accepted = S.unique_json(accepted_raw)
        files = accepted["file_sha256"]
        S.require(accepted["decision"] == decision and accepted["posture"] == "D" and accepted["step20_active"] is False
                  and accepted["assertion_promotions"] == 0 and accepted["cleanup_verified"] is True
                  and accepted["operator_exit_code"] == 0 and len(files) == count, INPUT)
        data = {f"{prefix}/{name}": S.pinned(root, f"{prefix}/{name}", pin) for name, pin in files.items()}
        archive.update(data)
        names = ("operation.json", "independent-closure.json", "operation-exit.json")
        old, closure, exited = (S.unique_json(data[f"{prefix}/{name}"]) for name in names)
        S.require(files["operation.json"] == accepted["packet_sha256"]
                  and files["independent-closure.json"] == accepted["independent_closure_sha256"]
                  and closure["cleanup_verified"] is True and closure["operator_exit_code"] == exited["exit_code"] == 0
                  and old["run_id"] == closure["run_id"] == exited["run_id"] == accepted["run_id"] != packet["run_id"]
                  and old["daemon"] == closure["daemon"] == packet["daemon"]
                  and old["image"] == closure["image"] == packet["image"]
                  and old["tools"]["sha256"] == packet["tools"]["sha256"] and old["target"]["network"] == "none"
                  and all(old["target"][key] != packet["target"][key] for key in ("container_name", "volume_name"))
                  and set(old["source8"]) == set(packet["source8"])
                  and all(pin == packet["source8"][name] for name, pin in old["source8"].items()
                          if not name.endswith("/history-manifest.json")), INPUT)
        source[acceptance_path] = accepted_raw
        source.update({f"{prefix}/{name}": data[f"{prefix}/{name}"] for name in names})
        snapshots[kind] = {"path": acceptance_path, "sha256": digest, "artifact_count": count, "run_id": old["run_id"],
                           "source": old["source"], "closure_sha256": files["independent-closure.json"]}
    return snapshots, source, archive


def configure_transport(recovery, root, protocol, bridge, observer):
    protocol.PHASES = variant.PHASES
    protocol.SCHEMA = variant.SCHEMA
    protocol.CLOCK_PHASES = protocol.CLOCK_PHASES | {"RESTART"}
    protocol.LIVE_PHASES = protocol.LIVE_PHASES - {"OLD_FENCE"}
    bridge.REMOTE = "/run/wa-f0-known-track-worker-restart"
    bridge.CODES.add(variant.BOUNDARY)
    prior_sessions = bridge.session_type

    def validator(phases):
        path = f"{recovery.ORIGINAL}/protocol.py"
        raw = recovery.read_pinned(root / path, recovery.ORIGINAL_PINS[path])
        previous = recovery.load_module(root / path, raw, "_workinants_track_restart_process_validation")
        return variant.worker_validator(recovery.recovery_protocol.bind(previous), phases)

    first, replacement = validator(variant.FIRST), validator(variant.REPLACEMENT)

    def sessions(raw, checkout_root, S, _outer_protocol):
        return variant.session_type(raw, checkout_root, S, prior_sessions, first, replacement)

    bridge.session_type = sessions
    previous_checks = observer.pair_expected

    def checks(scope, grants, full42, previous, phase, node, fixture, expected, tables):
        # These two additional observations use the real FINISH and INIT receipts.
        # Their inherited readback requires all 42 business-table hashes to stay fixed.
        return previous_checks(scope, grants, full42, previous, variant.ALIASES.get(phase, phase), node, fixture, expected, tables)

    observer.pair_expected = checks


def compose(root, archive, run_id, *, draft):
    recovery = predecessor(root)
    base, inherited = recovery.compose(root, archive, run_id, draft=True)
    _, packet, blobs, inner, manifest, nested, source8, bundle = base
    track, protocol, work, bridge, observer, _, _, modules = inherited
    S, P = modules[0].S, modules[0].P
    released = packet["known_track"]
    source_blobs = {name: blobs[name] for name in packet["source_pins"]}
    for name, pin in PRIOR_PINS.items():
        path = f"{PRIOR}/{name}"
        work.store(source_blobs, path, S.pinned(root, path, pin), S)
    for name in FILES:
        work.store(source_blobs, f"{HERE}/{name}", S.read(SCRIPT / name, 128 * 1024), S)
    snapshots, recorded, accepted = accepted_runs(root, packet, S)
    for path, raw in recorded.items():
        work.store(source_blobs, path, raw, S)
    entry = bridge.ENTRY
    original_child = source_blobs[released["runtime_origins"][entry]]
    rewritten = variant.child(original_child)
    runtime = {**released["runtime_files"], entry: {"bytes": len(rewritten), "sha256": S.sha(rewritten)}}
    derivation = {"base_path": released["runtime_origins"][entry], "base_sha256": variant.CHILD_SHA,
                  "derivation_path": f"{HERE}/variant.py", "runtime_sha256": runtime[entry]["sha256"]}
    source = None if draft else S.verify_committed(root, source_blobs)
    if source is not None:
        S.verify_committed(root, accepted, expected=source)
        _, prior_components = track.record_prior(root, packet, source_blobs, S)
        S.verify_committed(root, prior_components, expected=source)
        _, prior_track = recovery.accepted_track(root, packet, S)
        S.verify_committed(root, prior_track, expected=source)
    pins = {name: S.sha(raw) for name, raw in source_blobs.items()}
    for name, raw in source_blobs.items():
        work.store(blobs, name, raw, S)
    for name, origin in released["runtime_origins"].items():
        actual = rewritten if name == entry else source_blobs[origin]
        work.store(blobs, f"{CHILD}/{work.logical_path(name)}", actual, S)
    observer.recovery_grants.pop("OLD_FENCE")
    released.update(runtime_files=runtime, phases=list(variant.PHASES), prior_completion_and_ack=snapshots,
                    entrypoint_derivation=derivation, recovery_grants=observer.recovery_grants,
                    worker_1_phases=list(variant.FIRST), replacement_phases=list(variant.REPLACEMENT),
                    controlled_process_replacement_scope=True, old_lease_credential_transfer=False)
    directory = P.SCRATCH / f"wa-cloud-p0d-known-track-worker-restart-{run_id}"
    packet.update(schema=PACKET, source=source, status=DRAFT if draft else HELD, source_pins=pins,
                  source_aggregate_sha256=S.aggregate(pins), nested_manifest=P.bind(directory / "run-manifest.json", nested),
                  archive=P.bind(directory / "source8.tar", bundle))
    configure_transport(recovery, root, protocol, bridge, observer)
    return (directory, packet, blobs, inner, manifest, nested, source8, bundle), (recovery, inherited)


def make_packet(root, archive, *, draft):
    prepared, (_, inherited) = compose(root, archive, str(uuid.uuid4()), draft=draft)
    directory, packet, _, _, _, nested, source8, bundle = prepared
    basis = inherited[-1][0]
    P, S = basis.P, basis.S
    directory.mkdir(mode=0o700)
    P.private_path(directory, file=False)
    P.write_new(directory / "run-manifest.json", nested)
    P.write_new(directory / "source8.tar", bundle)
    P.write_source(directory / "source8", source8)
    raw = S.encode(packet)
    P.write_new(directory / "operation.json", raw)
    return {"packet": str(directory / "operation.json"), "sha256": S.sha(raw), "sources": len(packet["source_pins"]),
            "runtime": "NOT_RUN", "state": packet["status"]}


def read_closed(root, path, *, draft):
    recovery = predecessor(root)
    track, _ = recovery.original(root)
    work, _ = track.load_exact_work(root)
    _, (basis, _, _) = work.load_smoke(root).mechanism()
    S, P = basis.S, basis.P
    P.private_path(path.parent, file=False)
    raw = S.read(P.private_path(path, file=True))
    packet = S.unique_json(raw)
    S.require(packet["schema"] == PACKET and packet["status"] == (DRAFT if draft else HELD), INPUT)
    prepared, extras = compose(root, Path(packet["tools"]["path"]), packet["run_id"], draft=draft)
    directory, expected, _, _, _, nested, source8, bundle = prepared
    S.require(path == directory / "operation.json" and raw == S.encode(expected), INPUT)
    extras[1][-1][1].compare_source8(directory, nested, source8, bundle)
    return prepared, extras, raw


def reviews(directory, packet, raw, recovery, modules):
    basis, plan, _ = modules
    details = {**recovery.bindings(packet, raw, plan),
               "prior_completion_and_ack": packet["known_track"]["prior_completion_and_ack"],
               "entrypoint_derivation": packet["known_track"]["entrypoint_derivation"],
               "worker_1_phases": list(variant.FIRST), "replacement_phases": list(variant.REPLACEMENT),
               "old_lease_credential_transfer": False}
    source, source_sha = basis.P.read_review(directory / "source-review.json", schema=SOURCE_SCHEMA,
                                              bindings=details, scopes=SOURCE_SCOPES)
    literal, literal_sha = basis.P.read_review(
        directory / "literal-review.json", schema=LITERAL_SCHEMA,
        bindings={**details, "source_review_sha256": source_sha, "daemon": packet["daemon"],
                  "image": packet["image"], "target": packet["target"]}, scopes=LITERAL_SCOPES)
    authors = {"/root", AUTHOR}
    basis.S.require(source["source_author"] == literal["source_author"] == AUTHOR
                    and source["reviewer"] not in authors and literal["reviewer"] not in authors, INPUT)
    return {"source": source_sha, "literal": literal_sha, "source_reviewer": source["reviewer"],
            "literal_reviewer": literal["reviewer"]}


def owner_type(root, extras):
    recovery, inherited = extras
    track, _, _, _, _, _, _, modules = inherited
    S = modules[0].S
    recovery.CHILD = CHILD
    recovery.STAGE = STAGE
    recovery.PASS = PASS

    class Owner(recovery.owner_type(root, inherited)):
        def configure_program(self):
            super().configure_program()
            self.report["schema"] = "workinants.cloud-p0d-known-track-worker-restart-run-evidence.v1"
            self.report["known_track"].update(
                prior_completion_and_ack=self.operation["known_track"]["prior_completion_and_ack"],
                worker_replacement={"old_lease_credential_transferred": False},
                controlled_worker_process_replacement_observed=False,
            )

        def clock(self, phase, current):
            if phase != "RESTART":
                return super().clock(phase, current)
            state = self.report["known_track"]
            S.require(self.active_node.first_exited and self.active_node.replacement is None
                      and state["phases"]["FIRST_EXIT"]["status"] == "PASS", variant.BOUNDARY)
            measured = super().clock("RECLAIM", current)
            case = current["scope"]["cases"]["primary"]
            deadline = case["work"]["deadline_ms"]
            S.require(case["work"]["fence"] == 1 and case["work"]["state"] == "leased"
                      and case["work"]["effect_id"] is not None and case["track"]["coherent"]
                      and measured >= deadline, variant.BOUNDARY)
            state["phases"]["RESTART"]["db_clock_samples"] = state["phases"]["RECLAIM"].pop("db_clock_samples")
            state["worker_replacement"].update(
                original_lease_deadline_ms=deadline, expiry_observed_at_db_ms=measured,
                customer_recorded_at=case["customer"]["recorded_at"],
                expired_before_replacement_spawn=True,
            )
            self.program.save()
            return measured

        def invoke(self, session, phase, payload, server_ms):
            record = super().invoke(session, phase, payload, server_ms)
            if phase == "FIRST_EXIT":
                self.report["known_track"]["phases"][phase]["status"] = "CHILD_TERMINAL_PASS_PENDING_OBSERVATION"
                self.program.save()
            return record

        def observe(self, phase, tables, previous, fixture, expected, node=None, before_ms=None):
            current = super().observe(phase, tables, previous, fixture, expected, node, before_ms)
            if phase == "FINISH":
                state = self.report["known_track"]
                boundary = state["worker_replacement"]
                S.require(self.active_node.closed and boundary["first_worker_pid"] != boundary["replacement_worker_pid"]
                          and boundary["first_exit_code"] == boundary["replacement_exit_code"] == 0
                          and boundary["expired_before_replacement_spawn"] is True
                          and state["completed_original_effect_sha256"] == state["original_result_sha256"], variant.BOUNDARY)
                state["controlled_worker_process_replacement_observed"] = True
            return current

        def postchecks(self):
            prepared, checked, raw = read_closed(root, self.directory / "operation.json", draft=False)
            S.require(raw == self.raw and prepared[1] == self.operation
                      and reviews(self.directory, self.operation, raw, checked[0], checked[1][-1]) == self.reviews, INPUT)
            if self.report["status"] == "PASS_MACHINERY_SUBSET_ONLY":
                record = self.report["known_track"]
                S.require(record["status"] == PASS and record["controlled_worker_process_replacement_observed"] is True
                          and not self.transport.unknown and all(data["status"] == "PASS" for data in record["phases"].values()),
                          track.CLOSE)
            self.report["immutable_source_postcheck"] = "PASS"
            if self.transport.unknown:
                self.report["postcheck_remote_uncertainty_retained"] = True

    return Owner


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="action", required=True)
    for action in ("prepare", "verify", "execute"):
        option = commands.add_parser(action)
        option.add_argument("--tool-archive" if action == "prepare" else "--packet", type=Path, required=True)
        if action == "execute":
            option.add_argument(EXECUTE, action="store_true", dest="approved")
        else:
            option.add_argument("--draft", action="store_true")
            option.add_argument("--draft-checkout", type=Path)
    args = cli.parse_args(argv)
    try:
        draft = getattr(args, "draft", False)
        root = checkout(getattr(args, "draft_checkout", None), draft=draft)
        if args.action == "prepare":
            print(json.dumps(make_packet(root, args.tool_archive, draft=draft)))
            return 0
        if args.action == "execute" and not args.approved:
            raise ValueError(INPUT)
        prepared, extras, raw = read_closed(root, args.packet, draft=draft)
        recovery, inherited = extras
        modules = inherited[-1]
        basis, _, two = modules
        if args.action == "verify":
            print(basis.S.encode({"sha256": basis.S.sha(raw), "runtime": "NOT_RUN", "state": "HELD_VERIFIED"}).decode(), end="")
            return 0
        directory, packet = prepared[:2]
        approval = reviews(directory, packet, raw, recovery, modules)
        os.umask(0o077)
        basis.P.write_new(directory / "attempt.json", basis.S.encode({
            "run_id": packet["run_id"], "packet_sha256": basis.S.sha(raw), "reviews": approval,
        }))
        signal.signal(signal.SIGTERM, two.interrupt)
        signal.signal(signal.SIGHUP, two.interrupt)
        return owner_type(root, extras)(prepared, raw, approval).run()
    except BaseException as error:
        code = getattr(error, "code", str(error))
        print(code if type(code) is str and re.fullmatch(r"[A-Z0-9_]{1,100}", code) else INPUT)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
