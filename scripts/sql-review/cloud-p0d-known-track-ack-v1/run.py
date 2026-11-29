"""Prepare a finite known-lease Track commit acknowledgment fault rehearsal."""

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
HERE = "scripts/sql-review/cloud-p0d-known-track-ack-v1"
CHILD = f"{HERE}/child"
PRIOR = "scripts/sql-review/cloud-p0d-known-track-v1"
PRIOR_PINS = {
    "run.py": "6a280e784a4a9a0e9503d2dc0aea71fe83d7f84ec15a13b50a36e95623d2fe7e",
    "protocol.py": "5b8c12e904062812db9198e13e863536e273b5aaea5c35c7698548ce1119dd58",
    "verify_observer.py": "c7d999f7c4efc1c364bf0efa1b5989356fefba618164fdc93fe505677c9c2cfe",
}
FILES = ("run.py", "variant.py", "test_run.py", "README.md")
ACCEPTED = "context/reconciliation/cloud-phase0-evidence/2026-11-27/known-track-fcb1f25d"
ACCEPTANCE = "bce502f66bb3be669af1de1d18ea8c2760cb2d1ec8af17876e71ac8b47f5c069"
PACKET = "workinants.cloud-p0d-known-track-ack-operation.v1"
SOURCE_SCHEMA = "workinants.cloud-p0d-known-track-ack-source-review.v1"
LITERAL_SCHEMA = "workinants.cloud-p0d-known-track-ack-literal-review.v1"
SOURCE_SCOPES = ["exact_accepted_source8_track_customer_and_work",
                 "actual_commit_acknowledged_by_driver_withheld_only_from_application",
                 "closed_pool_fresh_same_lease_replay_and_independent_effect_evidence"]
LITERAL_SCOPES = ["exact_fresh_disposable_target_and_prior_owned_absence",
                  "pinned_postgresql_node_driver_and_source8",
                  "restricted_logins_and_separate_issuer_protected_stdin",
                  "bounded_transports_processes_and_exact_cleanup"]
AUTHOR = "/root/recovery_registration"
AUTHORS = {"/root", AUTHOR}
EXECUTE = "--execute-reviewed-cloud-p0d-known-track-ack-v1"
DRAFT = "SOURCE_DRAFT_NOT_RUN"
HELD = "HELD_PENDING_KNOWN_TRACK_ACK_REVIEWS"
STAGE = "P0D_KNOWN_TRACK_ACK"
PASS = "PASS_FINITE_KNOWN_TRACK_WITHHELD_COMMIT_ACK_AND_LIVE_REPLAY_ONLY"
INPUT = f"{STAGE}_INPUTS_CHANGED"


def checkout(override, draft):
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


def original(root):
    path = root / PRIOR
    modules = {}
    for name in ("protocol", "run"):
        leaf = f"{name}.py"
        file = path / leaf
        raw = read_pinned(file, PRIOR_PINS[leaf])
        loaded = ModuleType(f"_workinants_prior_track_{name}")
        loaded.__file__ = str(file)
        previous = sys.modules.get("protocol")
        if name == "run":
            sys.modules["protocol"] = modules["protocol"]
        try:
            exec(compile(raw, loaded.__file__, "exec", dont_inherit=True), loaded.__dict__)
        finally:
            if name == "run":
                if previous is None:
                    del sys.modules["protocol"]
                else:
                    sys.modules["protocol"] = previous
        modules[name] = loaded
    return modules["run"], modules["protocol"]


def previous_acceptance(root, packet, S):
    path = f"{ACCEPTED}/acceptance.json"
    raw = S.pinned(root, path, ACCEPTANCE)
    acceptance = S.unique_json(raw)
    files = acceptance["file_sha256"]
    S.require(acceptance["decision"] == "ACCEPT_EXACT_DISPOSABLE_KNOWN_CUSTOMER_WORK_FIRST_FREE_TRACK"
              and acceptance["posture"] == "D" and acceptance["step20_active"] is False
              and acceptance["cleanup_verified"] is True and acceptance["operator_exit_code"] == 0
              and acceptance["assertion_promotions"] == 0 and len(files) == 88, INPUT)
    retained = {f"{ACCEPTED}/{name}": S.pinned(root, f"{ACCEPTED}/{name}", digest) for name, digest in files.items()}
    retained[path] = raw
    packet_path, closure_path, exit_path = (f"{ACCEPTED}/{name}" for name in (
        "operation.json", "independent-closure.json", "operation-exit.json"))
    source, closure, receipt = (S.unique_json(retained[leaf]) for leaf in (packet_path, closure_path, exit_path))
    S.require(files["operation.json"] == acceptance["packet_sha256"]
              and files["independent-closure.json"] == acceptance["independent_closure_sha256"]
              and closure["cleanup_verified"] is True and receipt["exit_code"] == closure["operator_exit_code"] == 0
              and source["run_id"] == closure["run_id"] == receipt["run_id"] == acceptance["run_id"] != packet["run_id"]
              and source["daemon"] == closure["daemon"] == packet["daemon"]
              and source["image"] == closure["image"] == packet["image"]
              and source["tools"]["sha256"] == packet["tools"]["sha256"]
              and source["known_track"]["runtime_files"] == packet["known_track"]["runtime_files"]
              and all(source["target"][name] != packet["target"][name] for name in ("container_name", "volume_name"))
              and set(source["source8"]) == set(packet["source8"])
              and all(digest == packet["source8"][name] for name, digest in source["source8"].items()
                      if not name.endswith("/history-manifest.json")), INPUT)
    proof = {"path": path, "sha256": ACCEPTANCE, "artifact_count": len(files), "run_id": source["run_id"],
             "source": source["source"], "closure_sha256": files["independent-closure.json"]}
    critical = {leaf: retained[leaf] for leaf in (path, packet_path, closure_path, exit_path)}
    return proof, critical, retained


def compose(root, archive, run_id, *, draft):
    track, prior_protocol = original(root)
    old, (work, bridge, observer, smoke, renewal, modules) = track.compose(root, archive, run_id, draft=True)
    _, packet, blobs, inner, manifest, nested, source8, bundle = old
    basis = modules[0]
    P, S = basis.P, basis.S
    S.require(all(S.sha(blobs[f"{PRIOR}/{name}"]) == digest for name, digest in PRIOR_PINS.items()), INPUT)
    provenance, critical, track_blobs = previous_acceptance(root, packet, S)
    for name in FILES:
        work.store(blobs, f"{HERE}/{name}", S.read(SCRIPT / name, 128 * 1024), S)
    for name, raw in critical.items():
        work.store(blobs, name, raw, S)

    released = packet["known_track"]
    base = bridge.ENTRY
    child_source = f"{PRIOR}/child/{work.logical_path(base)}"
    rendered = variant.child(blobs[child_source])
    changed = {"bytes": len(rendered), "sha256": S.sha(rendered)}
    runtime = {name: info for name, info in released["runtime_files"].items() if name != base}
    runtime[variant.ENTRY] = changed
    directory = P.SCRATCH / f"wa-cloud-p0d-known-track-ack-{run_id}"
    source = None if draft else S.verify_committed(root, blobs)
    if source is not None:
        S.verify_committed(root, track_blobs, expected=source)
        _, components = track.record_prior(root, packet, blobs, S)
        S.verify_committed(root, components, expected=source)
    pins = {name: S.sha(raw) for name, raw in blobs.items()}
    released.update(runtime_files=runtime, phases=list(variant.PHASES), prior_track=provenance,
                    rendered_child=changed, compiled_adapter_changed=False,
                    measured_transport_failure=False, dispatcher_discovery_exercised=False,
                    post_lease_read_exercised=False, assertion_promotions=0)
    packet.update(schema=PACKET, status=DRAFT if draft else HELD, source=source, source_pins=pins,
                  source_aggregate_sha256=S.aggregate(pins), nested_manifest=P.bind(directory / "run-manifest.json", nested),
                  archive=P.bind(directory / "source8.tar", bundle))
    for name in runtime:
        logical = work.logical_path(name)
        data = rendered if name == variant.ENTRY else blobs[f"{PRIOR}/child/{logical}"]
        work.store(blobs, f"{CHILD}/{logical}", data, S)
    variant.bind_protocol(prior_protocol)
    variant.bind_observer(observer)
    bridge.REMOTE = "/run/wa-f0-known-track-ack"
    bridge.ENTRY = variant.ENTRY
    bridge.LOGIN = "known_track_ack_node"
    return ((directory, packet, blobs, inner, manifest, nested, source8, bundle),
            (track, work, bridge, observer, smoke, renewal, modules))


def make_packet(root, archive, *, draft):
    prepared, children = compose(root, archive, str(uuid.uuid4()), draft=draft)
    directory, packet, _, _, _, nested, source8, bundle = prepared
    basis = children[-1][0]
    P, S = basis.P, basis.S
    directory.mkdir(mode=0o700)
    P.private_path(directory, file=False)
    P.write_new(directory / "run-manifest.json", nested)
    P.write_new(directory / "source8.tar", bundle)
    P.write_source(directory / "source8", source8)
    raw = S.encode(packet)
    path = directory / "operation.json"
    P.write_new(path, raw)
    return {"packet": str(path), "sha256": S.sha(raw), "sources": len(packet["source_pins"]),
            "runtime": "NOT_RUN", "status": packet["status"]}


def read_closed(root, path, *, draft):
    track, _ = original(root)
    work, _ = track.load_exact_work(root)
    _, (basis, _, _) = work.load_smoke(root).mechanism()
    P, S = basis.P, basis.S
    P.private_path(path.parent, file=False)
    raw = S.read(P.private_path(path, file=True))
    packet = S.unique_json(raw)
    S.require(packet["schema"] == PACKET and packet["status"] == (DRAFT if draft else HELD), INPUT)
    built, children = compose(root, Path(packet["tools"]["path"]), packet["run_id"], draft=draft)
    directory, expected, _, _, _, nested, source8, bundle = built
    S.require(path == directory / "operation.json" and raw == S.encode(expected), INPUT)
    children[-1][1].compare_source8(directory, nested, source8, bundle)
    return built, children, raw


def bindings(packet, raw, plan):
    proof = packet["known_track"]
    return {**plan.review_bindings(packet, raw), "prior_track_acceptance_sha256": ACCEPTANCE,
            "entry_sha256": proof["entry_sha256"], "rendered_child": proof["rendered_child"],
            "runtime_files": proof["runtime_files"], "node_sha256": proof["node_sha256"],
            "driver_sha256": proof["driver_sha256"]}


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
    track, *prior = extras
    track.CHILD = CHILD
    track.STAGE = STAGE
    track.POST = f"{STAGE}_AFTER"
    track.PASS = PASS
    track.read_closed = read_closed
    track.reviews = reviews

    class Owner(track.owner_type(root, prior)):
        def configure_program(self):
            super().configure_program()
            self.report["schema"] = "workinants.cloud-p0d-known-track-ack-run-evidence.v1"
            self.report["known_track"].update(prior_track=self.operation["known_track"]["prior_track"],
                                               measured_transport_failure=False, post_lease_read_exercised=False,
                                               dispatcher_discovery_exercised=False)

    return Owner


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="operation", required=True)
    for action in ("prepare", "verify", "execute"):
        command = commands.add_parser(action)
        command.add_argument("--tool-archive" if action == "prepare" else "--packet", type=Path, required=True)
        if action == "execute":
            command.add_argument(EXECUTE, action="store_true", dest="approved")
        else:
            command.add_argument("--draft", action="store_true")
            command.add_argument("--draft-checkout", type=Path)
    opts = cli.parse_args(argv)
    try:
        draft = getattr(opts, "draft", False)
        root = checkout(getattr(opts, "draft_checkout", None), draft)
        if opts.operation == "prepare":
            print(json.dumps(make_packet(root, opts.tool_archive, draft=draft)))
            return 0
        if opts.operation == "execute" and not opts.approved:
            raise ValueError("P0D_KNOWN_TRACK_ACK_EXPLICIT_EXECUTION_REQUIRED")
        prepared, extras, raw = read_closed(root, opts.packet, draft=draft)
        basis, _, two = extras[-1]
        P, S = basis.P, basis.S
        if opts.operation == "verify":
            print(S.encode({"status": "HELD_VERIFIED", "runtime": "NOT_RUN", "sha256": S.sha(raw)}).decode(), end="")
            return 0
        directory, packet = prepared[:2]
        reviewed = reviews(directory, packet, raw, extras[-1])
        os.umask(0o077)
        P.write_new(directory / "attempt.json", S.encode({"run_id": packet["run_id"], "packet_sha256": S.sha(raw), "reviews": reviewed}))
        signal.signal(signal.SIGTERM, two.interrupt)
        signal.signal(signal.SIGHUP, two.interrupt)
        return owner_type(root, extras)(prepared, raw, reviewed).run()
    except BaseException as error:
        code = getattr(error, "code", str(error))
        print(code if type(code) is str and re.fullmatch(r"[A-Z0-9_]{1,100}", code) else INPUT)
        return 1


if __name__ == "__main__":
    sys.exit(main())
