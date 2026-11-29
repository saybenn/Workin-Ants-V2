"""Prepare or operate one exact two-claim race on a fresh source8 target."""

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

import race_protocol
import render

SCRIPT = Path(__file__).resolve().parent
HERE = "scripts/sql-review/cloud-p0d-known-work-claim-race-v1"
CHILD = f"{HERE}/child"
WORK = "scripts/sql-review/cloud-p0d-known-work-v1"
WORK_OWNER = f"{WORK}/run.py"
WORK_BRIDGE = f"{WORK}/node_session.py"
WORK_OWNER_SHA = "9f7df13672484604eda9aef25d0685934c0ff2e072ccc126fe0a3c77aeb58f3c"
WORK_BRIDGE_SHA = "13b060be1d6c3e1459bb836653a382996f9f5a7ebd02af6ab6b7625ddc9a668a"
PRIOR = "context/reconciliation/cloud-phase0-evidence/2026-11-27/work-d09e3bd8"
PRIOR_SHA = "25b706e727eacf8304ce38dfafabd351875ae7a2ca8f4b2e2691d929d0ceabc8"
AUTHORITY = ("AGENTS.md", "context/reconciliation/directives/cloud-phase0-standing-authority-2026-11-27.md",
             "context/reconciliation/cloud-phase0-execution.md")
FILES = {"run.py", "README.md", "render.py", "race_protocol.py", "test_run.py", "child/test-claim-race.mjs.txt"}
PACKET = "workinants.cloud-p0d-known-work-claim-race-operation.v1"
SOURCE_SCHEMA = "workinants.cloud-p0d-known-work-claim-race-source-review.v1"
LITERAL_SCHEMA = "workinants.cloud-p0d-known-work-claim-race-literal-review.v1"
SOURCE_SCOPES = ["accepted_work_owner_source8_known_setup_and_exact_claim_0_fields",
                 "two_unchanged_compiled_claim_calls_two_bound_backend_pairs_before_update",
                 "one_fence_1_winner_and_one_zero_row_refusal", "two_grants_one_work_delta_full42_native_full8"]
LITERAL_SCOPES = ["exact_current_cloud_daemon_image_and_fresh_owned_absence",
                  "committed_sources_runtime_pins_and_immutable_source8_history",
                  "fixed_stdin_only_finite_process_and_four_distinct_restricted_race_connections",
                  "unsafe_transport_sticky_and_exact_owned_cleanup"]
PASS = "PASS_FINITE_KNOWN_WORK_TWO_CLAIM_OVERLAP_ONLY"
INPUT = "P0D_KNOWN_WORK_CLAIM_RACE_INPUTS_CHANGED"
DRAFT, HELD = "SOURCE_DRAFT_NOT_RUN", "HELD_PENDING_EXACT_KNOWN_WORK_CLAIM_RACE_REVIEWS"
EXECUTE = "--execute-reviewed-cloud-p0d-known-work-claim-race-v1"
AUTHOR = "/root"


def checkout(override, draft):
    if override is not None and draft and override.is_absolute() and override.resolve(strict=True) == override:
        return override
    if override is None and SCRIPT == SCRIPT.parents[2] / HERE:
        return SCRIPT.parents[2]
    raise ValueError(INPUT)


def read_pinned(path, expected):
    def identity(info):
        return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_uid, info.st_gid,
                info.st_size, info.st_mtime_ns, info.st_ctime_ns)

    before = path.lstat()
    if path.resolve(strict=True) != path or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > 128 * 1024:
        raise ValueError(INPUT)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        opened = os.fstat(stream.fileno())
        raw = stream.read(128 * 1024 + 1)
        after = os.fstat(stream.fileno())
    if (not identity(before) == identity(opened) == identity(after) == identity(path.lstat())
            or len(raw) != before.st_size or sha256(raw).hexdigest() != expected):
        raise ValueError(INPUT)
    return raw


def module(path, raw, name):
    result = ModuleType(name)
    result.__file__ = str(path)
    exec(compile(raw, result.__file__, "exec", dont_inherit=True), result.__dict__)
    return result


def transform(raw, replacements):
    for before, after in replacements.items():
        if raw.count(before) != 1:
            raise ValueError(INPUT)
        raw = raw.replace(before, after)
    return raw


def load_work(root, *, race=False):
    owner_path, bridge_path = root / WORK_OWNER, root / WORK_BRIDGE
    owner = read_pinned(owner_path, WORK_OWNER_SHA)
    bridge = read_pinned(bridge_path, WORK_BRIDGE_SHA)
    if race:
        owner = transform(owner, {
            # The two setup phases and the two claiming transactions each retain a grant.
            b'len(value["grants"]) > len(validation.OUTCOMES)': b'len(value["grants"]) > 4',
            b"validation.grant_observation(phase, grants, old_grants, worker)":
                b"validation.grant_observation(phase, grants, old_grants, worker, node)",
            b'self.blobs[f"{CHILD}/{logical_path(leaf)}"]':
                b'self.blobs[plan["runtime_origins"][leaf]]',
        })
        bridge = transform(bridge, {
            b'REMOTE = "/run/wa-f0-known-work"': b'REMOTE = "/run/wa-f0-known-work-claim-race"',
            b'ENTRY = "known-work-child.mjs"': f'ENTRY = "{render.ENTRY}"'.encode(),
            b'LOGIN = "known_work_node"': b'LOGIN = "known_work_claim_race_node"',
            b"WA_P0D_WORK_ACK|": render.ACK.encode(),
            b"observed if type(observed) is str and observed in CODES else BRIDGE":
                b"observed if type(observed) is str and observed in CODES | {validation.VALIDATION} else BRIDGE",
        })
    session = module(bridge_path, bridge, "_workinants_claim_race_pipe")
    previous = sys.modules.get("node_session")
    sys.modules["node_session"] = session
    try:
        work = module(owner_path, owner, "_workinants_claim_race_basis")
    finally:
        if previous is None:
            del sys.modules["node_session"]
        else:
            sys.modules["node_session"] = previous
    if race:
        work.PHASES = race_protocol.PHASES
        work.CHECKPOINT_DELTAS["CLAIM"] = {work.WORK: 0, work.GRANTS: 2}
        work.PASS = PASS
        session.CODES.add(race_protocol.VALIDATION)
    return work


def prior_acceptance(root, packet, work, blobs, S):
    path = f"{PRIOR}/acceptance.json"
    raw = S.pinned(root, path, PRIOR_SHA)
    accepted = S.unique_json(raw)
    files = accepted["file_sha256"]
    S.require(accepted["schema"] == "workinants.cloud-p0d-known-work-acceptance.v1"
              and accepted["decision"] == "ACCEPT_EXACT_DISPOSABLE_KNOWN_WORK_LEASE_MECHANICS"
              and accepted["posture"] == "D" and accepted["cleanup_verified"] is True
              and accepted["operator_exit_code"] == 0 and accepted["assertion_promotions"] == 0
              and accepted["integrated_runtime_qualified"] is False and len(files) == 79, INPUT)
    archive = {f"{PRIOR}/{name}": S.pinned(root, f"{PRIOR}/{name}", pin) for name, pin in files.items()}
    names = ("operation.json", "independent-closure.json", "operation-exit.json", "evidence/run-evidence.json")
    op, closure, exit_record, outer = (S.unique_json(archive[f"{PRIOR}/{name}"]) for name in names)
    identity = {"commit": accepted["source_commit"], "tree": accepted["source_tree"]}
    old_pass = "PASS_FINITE_KNOWN_WORK_LEASE_MECHANICS_ONLY"
    S.require(files["operation.json"] == accepted["packet_sha256"] == exit_record["packet_sha256"]
              and files["independent-closure.json"] == accepted["independent_closure_sha256"]
              and files["evidence/run-evidence.json"] == accepted["outer_evidence_sha256"] == exit_record["outer_evidence_sha256"]
              and exit_record["exit_code"] == closure["operator_exit_code"] == 0 and exit_record["evidence_complete"] is True
              and exit_record["first_reported_failure"] is None and exit_record["node_status"] == accepted["known_work"]["status"] == old_pass
              and closure["decision"] == "EXACT_FINITE_KNOWN_WORK_LEASE_MECHANICS_AND_OWNED_CLEANUP_VERIFIED"
              and closure["cleanup_verified"] is True and op["run_id"] == outer["run_id"] == closure["run_id"] == accepted["run_id"] != packet["run_id"]
              and op["source"] == identity == {"commit": closure["source_commit"], "tree": closure["source_tree"]}
              and op["daemon"] == closure["daemon"] == packet["daemon"] and op["image"] == closure["image"] == packet["image"]
              and op["tools"]["sha256"] == packet["tools"]["sha256"]
              and all(op["target"][key] != packet["target"][key] for key in ("container_name", "volume_name"))
              and set(op["source8"]) == set(packet["source8"])
              and all(digest == packet["source8"][name] for name, digest in op["source8"].items() if not name.endswith("/history-manifest.json"))
              and op["known_work"]["runtime_files"] == packet["known_work"]["runtime_files"], INPUT)
    work.store(blobs, path, raw, S)
    for name in names:
        work.store(blobs, f"{PRIOR}/{name}", archive[f"{PRIOR}/{name}"], S)
    return {"path": path, "sha256": PRIOR_SHA, "run_id": accepted["run_id"], "artifact_count": len(files),
            "artifact_map_sha256": S.aggregate(files), "source": identity}, archive


def capture_child(root, work, packet, blobs, S):
    previous = packet["known_work"]["runtime_files"]
    prior_runtime = {name: value for name, value in previous.items() if name != "known-work-child.mjs"}
    origins = {name: f"{work.CHILD}/{work.logical_path(name)}" for name in prior_runtime}
    for name in (render.ENTRY, render.HELPER):
        stored = work.logical_path(name)
        raw = S.read(SCRIPT / "child" / stored, 128 * 1024)
        if name == render.ENTRY:
            S.require(raw == render.child(blobs[render.ORIGINAL]), render.CODE)
        path = f"{CHILD}/{stored}"
        work.store(blobs, path, raw, S)
        prior_runtime[name] = {"bytes": len(raw), "sha256": S.sha(raw)}
        origins[name] = path
    return prior_runtime, origins


def compose(root, archive, run_id, *, draft):
    work = load_work(root)
    old, smoke, renewal, modules, protocol = work.compose(root, archive, run_id, draft=True)
    _, packet, blobs, inner, manifest, nested, files, bundle = old
    S, P = modules[0].S, modules[0].P
    S.require(S.sha(blobs[WORK_OWNER]) == WORK_OWNER_SHA and S.sha(blobs[WORK_BRIDGE]) == WORK_BRIDGE_SHA, INPUT)
    for name in AUTHORITY:
        work.store(blobs, name, S.read(root / name, 512 * 1024), S)
    for leaf in FILES:
        work.store(blobs, f"{HERE}/{leaf}", S.read(SCRIPT / leaf, 128 * 1024), S)
    historical, history = prior_acceptance(root, packet, work, blobs, S)
    runtime, origins = capture_child(root, work, packet, blobs, S)
    source = None if draft else S.verify_committed(root, blobs)
    if source is not None:
        S.verify_committed(root, history, expected=source)
    derivative = load_work(root, race=True)
    directory = P.SCRATCH / f"wa-cloud-p0d-known-work-claim-race-{run_id}"
    pins = {name: S.sha(raw) for name, raw in blobs.items()}
    packet["known_work"].update(phases=list(race_protocol.PHASES), runtime_files=runtime, runtime_origins=origins,
                               prior_exact_work=historical, bounded_race_only=True, step20_active=False,
                               grant_instances_for_race=2, exact_claim_scope="claim-0", role_pairs=2)
    packet.update(schema=PACKET, status=DRAFT if draft else HELD, source=source, source_pins=pins, source_aggregate_sha256=S.aggregate(pins),
                  nested_manifest=P.bind(directory / "run-manifest.json", nested), archive=P.bind(directory / "source8.tar", bundle))
    return (directory, packet, blobs, inner, manifest, nested, files, bundle), (derivative, smoke, renewal, modules, race_protocol.bind(protocol))


def prepare(root, archive, *, draft):
    prepared, supports = compose(root, archive, str(uuid.uuid4()), draft=draft)
    directory, packet, _, _, _, nested, files, bundle = prepared
    S, P = supports[3][0].S, supports[3][0].P
    directory.mkdir(mode=0o700)
    P.private_path(directory, file=False)
    P.write_new(directory / "run-manifest.json", nested)
    P.write_new(directory / "source8.tar", bundle)
    P.write_source(directory / "source8", files)
    raw = S.encode(packet)
    P.write_new(directory / "operation.json", raw)
    return {"packet": str(directory / "operation.json"), "sha256": S.sha(raw), "sources": len(packet["source_pins"]),
            "runtime": "NOT_RUN", "status": packet["status"]}


def read_closed(root, path, *, draft):
    _, (basis, _, _) = load_work(root).load_smoke(root).mechanism()
    S, P = basis.S, basis.P
    P.private_path(path.parent, file=False)
    raw = S.read(P.private_path(path, file=True))
    packet = S.unique_json(raw)
    S.require(packet["schema"] == PACKET and packet["status"] == (DRAFT if draft else HELD), INPUT)
    prepared, supports = compose(root, Path(packet["tools"]["path"]), packet["run_id"], draft=draft)
    directory, expected, _, _, _, nested, files, bundle = prepared
    S.require(path == directory / "operation.json" and raw == S.encode(expected), INPUT)
    supports[3][1].compare_source8(directory, nested, files, bundle)
    return prepared, supports, raw


def bindings(packet, raw, plan):
    race = packet["known_work"]
    return {**plan.review_bindings(packet, raw), "prior_work_acceptance_sha256": race["prior_exact_work"]["sha256"],
            "runtime_files": race["runtime_files"], "node_sha256": race["node_sha256"], "driver_sha256": race["driver_sha256"]}


def reviews(directory, packet, raw, modules):
    basis, plan, _ = modules
    S, P = basis.S, basis.P
    detail = bindings(packet, raw, plan)
    source, source_sha = P.read_review(directory / "source-review.json", schema=SOURCE_SCHEMA, bindings=detail, scopes=SOURCE_SCOPES)
    literal_scope = {**detail, "source_review_sha256": source_sha, "daemon": packet["daemon"], "image": packet["image"], "target": packet["target"]}
    literal, literal_sha = P.read_review(directory / "literal-review.json", schema=LITERAL_SCHEMA, bindings=literal_scope, scopes=LITERAL_SCOPES)
    S.require(source["source_author"] == literal["source_author"] == AUTHOR and source["reviewer"] not in {"/root", AUTHOR}
              and literal["reviewer"] not in {"/root", AUTHOR}, INPUT)
    return {"source": source_sha, "literal": literal_sha, "source_reviewer": source["reviewer"], "literal_reviewer": literal["reviewer"]}


def owner_type(root, supports):
    work, smoke, renewal, modules, validation = supports
    S = modules[0].S

    class Owner(work.owner_type(root, smoke, renewal, modules, validation)):
        def configure_program(self):
            super().configure_program()
            self.report["schema"] = "workinants.cloud-p0d-known-work-claim-race-run-evidence.v1"
            self.report["known_work"].update(bounded_race_only=True, step20_active=False,
                                            database_row_lock_wait_measured=False, dispatcher_qualified=False)
            self.program.SAFE_FAILURE_CODES |= {INPUT, render.CODE, race_protocol.VALIDATION}

        def postchecks(self):
            prepared, checked, raw = read_closed(root, self.directory / "operation.json", draft=False)
            S.require(raw == self.raw and prepared[1] == self.operation and reviews(self.directory, self.operation, raw, checked[3]) == self.reviews, INPUT)
            if self.report["status"] == "PASS_MACHINERY_SUBSET_ONLY":
                state = self.report["known_work"]
                S.require(state["status"] == PASS and all(value["status"] == "PASS" for value in state["phases"].values())
                          and not self.transport.unknown and state["full8"]["all_eight_columns_unchanged"] is True
                          and state["full8"]["history_count"] == 2, work.CLOSE)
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
            print(json.dumps(prepare(root, args.tool_archive, draft=draft)))
            return 0
        if args.action == "execute" and not args.approved:
            raise ValueError("P0D_KNOWN_WORK_CLAIM_RACE_EXPLICIT_EXECUTION_REQUIRED")
        prepared, supports, raw = read_closed(root, args.packet, draft=draft)
        modules = supports[3]
        basis, _, two = modules
        S, P = basis.S, basis.P
        if args.action == "verify":
            print(S.encode({"status": "HELD_VERIFIED", "runtime": "NOT_RUN", "sha256": S.sha(raw)}).decode(), end="")
            return 0
        directory, packet = prepared[:2]
        approved = reviews(directory, packet, raw, modules)
        os.umask(0o077)
        P.write_new(directory / "attempt.json", S.encode({"run_id": packet["run_id"], "packet_sha256": S.sha(raw), "reviews": approved}))
        signal.signal(signal.SIGTERM, two.interrupt)
        signal.signal(signal.SIGHUP, two.interrupt)
        return owner_type(root, supports)(prepared, raw, approved).run()
    except BaseException as error:
        code = getattr(error, "code", str(error))
        print(code if type(code) is str and re.fullmatch(r"[A-Z0-9_]{1,100}", code) else "P0D_KNOWN_WORK_CLAIM_RACE_HELD")
        return 1


if __name__ == "__main__":
    sys.exit(main())
