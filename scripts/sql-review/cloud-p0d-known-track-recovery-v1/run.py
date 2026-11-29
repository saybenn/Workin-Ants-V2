"""Prepare or execute the separately reviewed known-ID Work completion proof."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import signal
import stat
import sys
import time
from types import ModuleType
import uuid

import recovery_protocol
import verify_recovery


SCRIPT = Path(__file__).resolve().parent
HERE = "scripts/sql-review/cloud-p0d-known-track-recovery-v1"
CHILD = f"{HERE}/child"
ORIGINAL = "scripts/sql-review/cloud-p0d-known-track-v1"
ORIGINAL_PINS = {
    f"{ORIGINAL}/run.py": "6a280e784a4a9a0e9503d2dc0aea71fe83d7f84ec15a13b50a36e95623d2fe7e",
    f"{ORIGINAL}/protocol.py": "5b8c12e904062812db9198e13e863536e273b5aaea5c35c7698548ce1119dd58",
    f"{ORIGINAL}/observe.sql": "2707f79c79bb617b71fd7ca539c963761cde29b105031698aab858c82946cb8c",
}
ACCEPTED = "context/reconciliation/cloud-phase0-evidence/2026-11-27/known-track-fcb1f25d"
ACCEPTANCE_SHA = "bce502f66bb3be669af1de1d18ea8c2760cb2d1ec8af17876e71ac8b47f5c069"
CHILD_SHA = "734cd4b5b636fc05f47c102666b7f23281a2afefad585f199c1dd024eb8eac04"
EXECUTE = "--execute-reviewed-cloud-p0d-known-track-recovery-v1"
PACKET = "workinants.cloud-p0d-known-track-recovery-operation.v1"
SOURCE_SCHEMA = "workinants.cloud-p0d-known-track-recovery-source-review.v1"
LITERAL_SCHEMA = "workinants.cloud-p0d-known-track-recovery-literal-review.v1"
SOURCE_SCOPES = ["exact_accepted_source8_track_customer_and_work", "compiled_current_fence_attachment_recovery_and_work_state_only",
                 "independent_full42_native_full8_and_exact_issuer_binding", "same_registered_track_capability_no_new_access"]
LITERAL_SCOPES = ["exact_fresh_disposable_target_and_prior_owned_absence", "pinned_postgresql_node_driver_and_source8",
                  "restricted_logins_and_separate_issuer_protected_stdin", "bounded_transports_processes_and_exact_cleanup"]
AUTHOR = "/root"
AUTHORS = {AUTHOR, "/root/track_node"}
DRAFT = "SOURCE_DRAFT_NOT_RUN"
HELD = "HELD_PENDING_KNOWN_TRACK_RECOVERY_REVIEWS"
STAGE = "P0D_KNOWN_TRACK_RECOVERY"
PASS = "PASS_FINITE_KNOWN_TRACK_HIGHER_FENCE_COMPLETION_ONLY"
INPUT = f"{STAGE}_INPUTS_CHANGED"
ENTRY = "known-track-recovery-child.mjs"
OBS_SQL = "known-track-recovery-observer.sql"
OPERATION_FILES = {"run.py", "recovery_protocol.py", "verify_recovery.py", "test_run.py", "README.md"}


def checkout(override, draft):
    if override is not None and draft and override.is_absolute() and override.resolve(strict=True) == override:
        return override
    if override is None and SCRIPT == SCRIPT.parents[2] / HERE:
        return SCRIPT.parents[2]
    raise ValueError(INPUT)


def read_pinned(path, expected):
    before = path.lstat()
    if path.resolve(strict=True) != path or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > 128 * 1024:
        raise ValueError(INPUT)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        opened = os.fstat(stream.fileno())
        raw = stream.read(128 * 1024 + 1)
        after = os.fstat(stream.fileno())
    def identity(info):
        return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid, info.st_nlink,
                info.st_size, info.st_mtime_ns, info.st_ctime_ns)
    if not identity(before) == identity(opened) == identity(after) == identity(path.lstat()):
        raise ValueError(INPUT)
    if len(raw) != before.st_size or sha256(raw).hexdigest() != expected:
        raise ValueError(INPUT)
    return raw


def load_module(path, raw, name):
    module = ModuleType(name)
    module.__file__ = str(path)
    exec(compile(raw, module.__file__, "exec", dont_inherit=True), module.__dict__)
    return module


def original(root):
    path = root / ORIGINAL
    protocol_path = path / "protocol.py"
    owner_path = path / "run.py"
    old_protocol = load_module(protocol_path, read_pinned(protocol_path, ORIGINAL_PINS[f"{ORIGINAL}/protocol.py"]),
                               "_workinants_track_prior_protocol")
    previous = sys.modules.get("protocol")
    sys.modules["protocol"] = old_protocol
    try:
        track = load_module(owner_path, read_pinned(owner_path, ORIGINAL_PINS[f"{ORIGINAL}/run.py"]), "_workinants_track_prior_owner")
    finally:
        if previous is None:
            del sys.modules["protocol"]
        else:
            sys.modules["protocol"] = previous
    return track, old_protocol


def recovery_bridge(track, root, protocol):
    raw = track.bootstrap_read(root, track.WORK_BRIDGE, track.WORK_BRIDGE_SHA)
    replacements = {
        b'REMOTE = "/run/wa-f0-known-work"': b'REMOTE = "/run/wa-f0-known-track-recovery"',
        b'ENTRY = "known-work-child.mjs"': b'ENTRY = "known-track-recovery-child.mjs"',
        b'LOGIN = "known_work_node"': b'LOGIN = "known_track_recovery_node"',
        b'"WA_P0D_WORK_ACK|"': b'"WA_P0D_TRACK_RECOVERY_ACK|"',
        b'observed if type(observed) is str and observed in CODES else BRIDGE':
            b'observed if type(observed) is str and observed in CODES | {validation.VALIDATION} else BRIDGE',
    }
    for old, new in replacements.items():
        if raw.count(old) != 1:
            raise ValueError(INPUT)
        raw = raw.replace(old, new)
    bridge = load_module(root / track.WORK_BRIDGE, raw, "_workinants_track_recovery_pipe")
    bridge.CODES.add(protocol.VALIDATION)
    return bridge


def accepted_track(root, packet, S):
    acceptance_path = f"{ACCEPTED}/acceptance.json"
    acceptance_bytes = S.pinned(root, acceptance_path, ACCEPTANCE_SHA)
    acceptance = S.unique_json(acceptance_bytes)
    files = acceptance["file_sha256"]
    S.require(acceptance["decision"] == "ACCEPT_EXACT_DISPOSABLE_KNOWN_CUSTOMER_WORK_FIRST_FREE_TRACK"
              and acceptance["posture"] == "D" and acceptance["step20_active"] is False
              and acceptance["cleanup_verified"] is True and acceptance["operator_exit_code"] == 0
              and acceptance["assertion_promotions"] == 0 and len(files) == 88, INPUT)
    archived = {f"{ACCEPTED}/{name}": S.pinned(root, f"{ACCEPTED}/{name}", digest) for name, digest in files.items()}
    archived[acceptance_path] = acceptance_bytes
    previous = S.unique_json(archived[f"{ACCEPTED}/operation.json"])
    closure = S.unique_json(archived[f"{ACCEPTED}/independent-closure.json"])
    generated_history = "prisma/local-f0-runtime-lease-history-v1/history-manifest.json"
    S.require(files["operation.json"] == acceptance["packet_sha256"] and files["independent-closure.json"] == acceptance["independent_closure_sha256"]
              and closure["cleanup_verified"] is True and closure["operator_exit_code"] == 0
              and previous["run_id"] == closure["run_id"] == acceptance["run_id"] != packet["run_id"]
              and previous["daemon"] == closure["daemon"] == packet["daemon"]
              and previous["image"] == closure["image"] == packet["image"]
              and previous["tools"]["sha256"] == packet["tools"]["sha256"]
              and all(previous["target"][key] != packet["target"][key] for key in ("container_name", "volume_name"))
              and set(previous["source8"]) == set(packet["source8"])
              and all(old == packet["source8"][name] for name, old in previous["source8"].items() if name != generated_history), INPUT)
    return {"sha256": ACCEPTANCE_SHA, "artifact_count": len(files), "run_id": acceptance["run_id"],
            "closure_sha256": files["independent-closure.json"], "source": previous["source"],
            "source_path": acceptance_path}, archived


def capture_child(root, work, old, blobs, S):
    raw = S.pinned(root, f"{CHILD}/manifest.json", CHILD_SHA) if SCRIPT == root / HERE else read_pinned(SCRIPT / "child/manifest.json", CHILD_SHA)
    release = S.unique_json(raw)
    prior_runtime = old["runtime_files"]
    reused = {name for name in prior_runtime if name != "known-track-child.mjs"}
    added = {ENTRY, "compiled/proof/complete-known-track-recovery.js"}
    runtime = release["runtime_files"]
    support = release["support_files"]
    S.require(release["schema"] == "workinants.p0d-known-track-recovery-child-source-manifest.v1"
              and release["author"] == "/root/track_node" and release["posture"] == "D" and release["execution"] == "NOT_RUN"
              and release["assertion_promotions"] == 0 and release["node"]["sha256"] == old["node_sha256"]
              and set(runtime) == reused | added and all(runtime[name] == prior_runtime[name] for name in reused)
              and set(support) == {"emit.cjs", "prepare.py", "test-child.mjs", "complete-known-track-recovery.ts"}, INPUT)
    origins = {}
    for name, pin in {**runtime, **support}.items():
        S.require(S.valid_name(name), INPUT)
        stored = work.logical_path(name)
        if name in reused:
            origin = f"{ORIGINAL}/child/{stored}"
            data = blobs[origin]
        else:
            origin = f"{CHILD}/{stored}"
            data = S.read(SCRIPT / "child" / stored, 128 * 1024)
            work.store(blobs, origin, data, S)
        S.require(pin == {"bytes": len(data), "sha256": S.sha(data)}, INPUT)
        if name in runtime:
            origins[name] = origin
    work.store(blobs, f"{CHILD}/manifest.json", raw, S)
    return {**old, "runtime_files": runtime, "runtime_origins": origins, "child_manifest_sha256": CHILD_SHA}


def recovery_grants(blobs, track, S):
    prior = S.unique_json(blobs[f"{ORIGINAL}/expected-grants.json"])
    old_work = S.unique_json(blobs[f"{track.WORK}/child/worker-fixture.json"])
    claim = prior["CLAIM"]
    known = {**claim, "generation": 1, "fields_sha256": "283162ed4613ee711578fd4dad8413ca649285de12ec089fc9f1e7ae0edbe3a3"}
    old_fields = old_work["grants"]["claim-1"]["allowedFields"]
    prefix = old_fields[0].split("/", 2)[:2]
    S.require(len(old_fields) == 20 and all(field.split("/", 2)[:2] == prefix for field in old_fields), INPUT)
    remapped = [f"RuntimeWorkItem/{known['target_id']}/{field.split('/', 2)[2]}" for field in old_fields]
    S.require(S.sha("\n".join(remapped).encode()) == known["fields_sha256"], INPUT)

    # Exact 90-field projections derived independently from the accepted A-process2 grant.
    enrollment = prior["ENROLL"]
    old_fence = {**enrollment, "fields_sha256": "df23e64c633abb44fedc46da15ffdb9a6577115082254b308f0cb49258ae6e7e"}
    completion = {**enrollment, "generation": 2, "fields_sha256": "049ac48dabd9686b37e6d4380bca4b9886c638dd148001714e6e70dc20b40167"}
    return {"RECLAIM": known, "OLD_FENCE": old_fence, "COMPLETE": completion, "COMPLETE_AGAIN": completion}


def compose(root, archive, run_id, *, draft):
    track, previous_protocol = original(root)
    old, (work, _, prior_observer, smoke, renewal, modules) = track.compose(root, archive, run_id, draft=True)
    _, packet, blobs, inner, manifest, nested, source8, bundle = old
    basis, _, _ = modules
    S, P = basis.S, basis.P
    for path, digest in ORIGINAL_PINS.items():
        work.store(blobs, path, S.pinned(root, path, digest), S)
    for name in OPERATION_FILES:
        work.store(blobs, f"{HERE}/{name}", S.read(SCRIPT / name, 256 * 1024), S)
    child = capture_child(root, work, packet["known_track"], blobs, S)
    accepted, archive_blobs = accepted_track(root, packet, S)
    for name in ("acceptance.json", "operation.json", "independent-closure.json", "operation-exit.json"):
        work.store(blobs, f"{ACCEPTED}/{name}", archive_blobs[f"{ACCEPTED}/{name}"], S)
    extra_grants = recovery_grants(blobs, track, S)
    scope_sql = verify_recovery.recovery_sql(blobs[f"{ORIGINAL}/observe.sql"])
    protocol = recovery_protocol.bind(previous_protocol)
    bridge = recovery_bridge(track, root, protocol)
    observer = verify_recovery.RecoveryObservation(prior_observer, extra_grants)
    directory = P.SCRATCH / f"wa-cloud-p0d-known-track-recovery-{run_id}"
    source = None
    if not draft:
        source = S.verify_committed(root, blobs)
        S.verify_committed(root, archive_blobs, expected=source)
        _, component_blobs = track.record_prior(root, packet, blobs, S)
        S.verify_committed(root, component_blobs, expected=source)
    pins = {name: S.sha(raw) for name, raw in blobs.items()}
    child.update(phases=list(protocol.PHASES), prior_track=accepted, observer_sql_sha256=S.sha(scope_sql),
                 recovery_grants=extra_grants, original_effect_fence=1, completion_fence=2,
                 terminal_receipt_recovery=False, dispatcher_discovery=False, assertion_promotions=0,
                 interrupted_worker_process_exercised=False)
    packet.update(schema=PACKET, source=source, status=DRAFT if draft else HELD, source_pins=pins,
                  source_aggregate_sha256=S.aggregate(pins), nested_manifest=P.bind(directory / "run-manifest.json", nested),
                  archive=P.bind(directory / "source8.tar", bundle), known_track=child)
    for name, origin in child["runtime_origins"].items():
        work.store(blobs, f"{CHILD}/{work.logical_path(name)}", blobs[origin], S)
    work.store(blobs, OBS_SQL, scope_sql, S)
    prepared = (directory, packet, blobs, inner, manifest, nested, source8, bundle)
    return prepared, (track, protocol, work, bridge, observer, smoke, renewal, modules)


def make_packet(root, archive, *, draft):
    prepared, extras = compose(root, archive, str(uuid.uuid4()), draft=draft)
    directory, packet, _, _, _, nested, source8, bundle = prepared
    basis = extras[-1][0]
    S, P = basis.S, basis.P
    directory.mkdir(mode=0o700)
    P.private_path(directory, file=False)
    P.write_new(directory / "run-manifest.json", nested)
    P.write_new(directory / "source8.tar", bundle)
    P.write_source(directory / "source8", source8)
    raw = S.encode(packet)
    path = directory / "operation.json"
    P.write_new(path, raw)
    return {"packet": str(path), "sha256": S.sha(raw), "sources": len(packet["source_pins"]),
            "runtime": "NOT_RUN", "state": packet["status"]}


def read_closed(root, path, *, draft):
    track, _ = original(root)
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
    extras[-1][1].compare_source8(directory, nested, source8, bundle)
    return prepared, extras, raw


def bindings(packet, raw, plan):
    track = packet["known_track"]
    return {**plan.review_bindings(packet, raw), "previous_track_acceptance_sha256": ACCEPTANCE_SHA,
            "child_manifest_sha256": CHILD_SHA, "observer_sql_sha256": track["observer_sql_sha256"],
            "runtime_files": track["runtime_files"], "recovery_grants": track["recovery_grants"],
            "node_sha256": track["node_sha256"], "driver_sha256": track["driver_sha256"]}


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


def owner_type(root, extras):
    track, protocol, work, bridge, observer, smoke, renewal, modules = extras
    S = modules[0].S
    track.protocol = protocol
    track.CHILD = CHILD
    track.STAGE = STAGE
    track.POST = f"{STAGE}_AFTER"
    track.PASS = PASS

    class Owner(track.owner_type(root, (work, bridge, observer, smoke, renewal, modules))):
        def configure_program(self):
            super().configure_program()
            self.report["schema"] = "workinants.cloud-p0d-known-track-recovery-run-evidence.v1"
            self.report["known_track"].update(prior_track=self.operation["known_track"]["prior_track"],
                                               dispatcher_discovery_exercised=False, post_lease_read_exercised=False,
                                               interrupted_worker_process_exercised=False)

        def closed_record(self, source):
            return super().closed_record(OBS_SQL if source == f"{ORIGINAL}/observe.sql" else source)

        def clock(self, phase, current):
            name = f"{STAGE}_{phase}_CLOCK"
            self.stage(name)
            original_scope = current["scope"]
            check = self.report["known_track"]["phases"][phase]
            samples = []
            check["db_clock_samples"] = samples

            def sample():
                with self.closed(name):
                    measured = observer.read_scope(self.closed_record(OBS_SQL))
                samples.append(measured["server_ms"])
                self.program.save()
                S.require(measured["restricted_clients"] == 0 and track.clock_only(measured) == track.clock_only(original_scope)
                          and measured["server_ms"] >= original_scope["server_ms"], track.CLOCK)
                return measured

            measured = sample()
            current_ms = measured["server_ms"]
            row = measured["cases"]["primary"]["work"]
            if phase == "CLAIM":
                S.require(row["state"] == "pending" and row["deadline_ms"] is None and not row["live"], track.CLOCK)
            elif phase == "RECLAIM":
                remaining = row["deadline_ms"] - current_ms
                S.require(row["state"] == "leased" and row["fence"] == 1 and remaining <= protocol.LEASE_MS
                          and row["live"] is (remaining > 0), track.CLOCK)
                if remaining > 0:
                    delay = (remaining + 250) / 1000
                    self.active_node.limit(delay + 1)
                    time.sleep(delay)
                    measured = sample()
                    current_ms = measured["server_ms"]
                    row = measured["cases"]["primary"]["work"]
                S.require(current_ms >= row["deadline_ms"] and current_ms >= samples[0] and not row["live"], track.CLOCK)
            else:
                state = "completed" if phase == "COMPLETE_AGAIN" else "leased"
                S.require(row["state"] == state and row["live"] is (state == "leased")
                          and row["deadline_ms"] - current_ms >= 2000, track.CLOCK)
            return current_ms

        def observe(self, phase, tables, previous, fixture, grants_expected, node=None, before_ms=None):
            current = super().observe(phase, tables, previous, fixture, grants_expected, node, before_ms)
            state = self.report["known_track"]
            if phase == "ENROLL":
                state["original_result_sha256"] = node["track"]["result_sha256"]
            elif phase in verify_recovery.RECOVERY_PHASES:
                old = previous["scope"]["cases"]["primary"]["work"]
                stamp = current["scope"]["server_ms"]
                if phase == "RECLAIM":
                    S.require(old["deadline_ms"] <= before_ms <= stamp, track.CLOCK)
                    state["expired_original_lease_before_reclaim"] = True
                else:
                    S.require(before_ms <= stamp < old["deadline_ms"], track.CLOCK)
                if phase == "COMPLETE":
                    details = node["track"]
                    S.require(before_ms <= details["live_work_at_ms"] <= stamp
                              and details["result_sha256"] == state["original_result_sha256"], track.STATE)
                    state["completed_original_effect_sha256"] = details["result_sha256"]
            return current

        def postchecks(self):
            prepared, checked, raw = read_closed(root, self.directory / "operation.json", draft=False)
            S.require(raw == self.raw and prepared[1] == self.operation
                      and reviews(self.directory, self.operation, raw, checked[-1]) == self.reviews, INPUT)
            if self.report["status"] == "PASS_MACHINERY_SUBSET_ONLY":
                record = self.report["known_track"]
                S.require(record["status"] == PASS and not self.transport.unknown
                          and all(data["status"] == "PASS" for data in record["phases"].values()), track.CLOSE)
            self.report["immutable_source_postcheck"] = "PASS"
            if self.transport.unknown:
                self.report["postcheck_remote_uncertainty_retained"] = True

    return Owner


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="action", required=True)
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
        root = checkout(getattr(args, "draft_checkout", None), draft)
        if args.action == "prepare":
            print(json.dumps(make_packet(root, args.tool_archive, draft=draft)))
            return 0
        if args.action == "execute" and not args.approved:
            raise ValueError(f"{STAGE}_EXPLICIT_EXECUTION_REQUIRED")
        prepared, extras, raw = read_closed(root, args.packet, draft=draft)
        directory, packet = prepared[:2]
        modules = extras[-1]
        basis, _, two = modules
        if args.action == "verify":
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
    raise SystemExit(main())
