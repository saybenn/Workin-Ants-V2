"""Prepare or run one independently reviewed local Identity binding proof."""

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
from types import ModuleType
import uuid

import fixture
import protocol

SCRIPT = Path(__file__).resolve().parent
HERE = "scripts/sql-review/cloud-p0e-known-identity-v1"
CHILD = HERE + "/child"
BASIS = "scripts/sql-review/cloud-p0d-known-work-v1"
OWNER = BASIS + "/run.py"
BRIDGE = BASIS + "/node_session.py"
OWNER_SHA = "9f7df13672484604eda9aef25d0685934c0ff2e072ccc126fe0a3c77aeb58f3c"
BRIDGE_SHA = "13b060be1d6c3e1459bb836653a382996f9f5a7ebd02af6ab6b7625ddc9a668a"
AUTHORITY = ("AGENTS.md", "context/reconciliation/directives/cloud-phase0-standing-authority-2026-11-27.md",
             "context/reconciliation/cloud-phase0-execution.md")
FILES = {"run.py", "README.md", "test_run.py", "protocol.py", "fixture.py", "seed.sql", "observe.sql"}
NODE_MAIN = "known-identity-child.mjs"
COMPILED = {"package.json", "server/platform/persistence/owner-transaction.js", "proof/confirm-known-provider-account.js"}
OWNER_TS = "server/platform/persistence/owner-transaction.ts"
ADAPTER_TS = "confirm-known-provider-account.ts"
ADAPTER_TS_SHA = "3a0056f5ddf6710bb805627359fa6c1c308955af851edd90c1892f79caf1327b"
ADAPTER_JS_SHA = "8a83f8f9f3689ece46111ab18a320dfdb55181e7e2246ec6615ed32b3ac38b6c"
SUPPORT = {ADAPTER_TS, "emit.cjs", "prepare.py", "test-binding.cjs", "test-child.mjs"}
POLICY = "scoped-read-companion.v1"
PACKET = "workinants.cloud-p0e-known-identity-operation.v1"
SOURCE_SCHEMA = "workinants.cloud-p0e-known-identity-source-review.v1"
LITERAL_SCHEMA = "workinants.cloud-p0e-known-identity-literal-review.v1"
SOURCE_SCOPES = ["accepted_synthetic_account_user_security_projection_and_unchanged_source8",
                 "exact_compiled_SH001_known_account_boolean_confirmation",
                 "current_App_grant_and_separate_issuer_revocation_after_bind",
                 "typed_phase_closure_and_full42_native_full8_parity"]
LITERAL_SCOPES = ["fresh_exact_cloud_daemon_pinned_PostgreSQL_17_image_and_owned_target_absence",
                  "exact_committed_packet_source8_node_Postgresjs_and_fixture_readback",
                  "restricted_App_separate_issuer_stdin_only_and_bounded_read_and_revocation",
                  "sticky_uncertainty_and_exact_owned_container_volume_private_cleanup"]
PASS = "PASS_FINITE_P0E_KNOWN_LOCAL_ACCOUNT_AND_CURRENT_GRANT_ONLY"
STAGE = "P0E_KNOWN_IDENTITY"
POST = STAGE + "_AFTER"
INPUT = STAGE + "_INPUTS_CHANGED"
ENTRY = STAGE + "_ENTRY_UNCONFIRMED"
COPY = STAGE + "_RUNTIME_COPY_UNCONFIRMED"
STATE = STAGE + "_STATE_UNCONFIRMED"
CLOSE = STAGE + "_BACKEND_CLOSURE_UNCONFIRMED"
STOP = STAGE + "_TYPED_NODE_STOP"
PARITY = STAGE + "_NATIVE_LEDGER_PARITY_UNCONFIRMED"
EXECUTE = "--execute-reviewed-cloud-p0e-known-identity-v1"
AUTHOR = "/root/track_owner"
AUTHORS = {"/root", AUTHOR, "/root/track_node"}
DRAFT = "SOURCE_DRAFT_NOT_RUN"
HELD = "HELD_PENDING_EXACT_KNOWN_IDENTITY_REVIEWS"
GRANTS = "platform.database_action_grant"


def root_path(override, draft):
    if override is not None:
        if draft and override.is_absolute() and override.resolve(strict=True) == override:
            return override
    elif SCRIPT == SCRIPT.parents[2] / HERE:
        return SCRIPT.parents[2]
    raise ValueError(INPUT)


def bootstrap(root, name, expected):
    def identity(st):
        return (st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid, st.st_nlink, st.st_size, st.st_mtime_ns, st.st_ctime_ns)

    path = root / name
    before = path.lstat()
    if path.resolve(strict=True) != path or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise ValueError(INPUT)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as handle:
        opened = os.fstat(handle.fileno())
        raw = handle.read(128 * 1024 + 1)
        ended = os.fstat(handle.fileno())
    if (not identity(before) == identity(opened) == identity(ended) == identity(path.lstat())
            or len(raw) != before.st_size or hashlib.sha256(raw).hexdigest() != expected):
        raise ValueError(INPUT)
    return raw


def load_work(root):
    def module(name, relative, raw):
        value = ModuleType(name)
        value.__file__ = str(root / relative)
        exec(compile(raw, value.__file__, "exec", dont_inherit=True), value.__dict__)
        return value

    raw = bootstrap(root, BRIDGE, BRIDGE_SHA)
    original = module("_workinants_known_identity_original_pipe", BRIDGE, raw)
    old = sys.modules.get("node_session")
    sys.modules["node_session"] = original
    try:
        work = module("_workinants_known_identity_work_basis", OWNER, bootstrap(root, OWNER, OWNER_SHA))
    finally:
        if old is None:
            del sys.modules["node_session"]
        else:
            sys.modules["node_session"] = old
    replacements = {
        b'REMOTE = "/run/wa-f0-known-work"': b'REMOTE = "/run/wa-f0-known-identity"',
        b'ENTRY = "known-work-child.mjs"': f'ENTRY = "{NODE_MAIN}"'.encode(),
        b'LOGIN = "known_work_node"': b'LOGIN = "known_identity_node"',
        b'"WA_P0D_WORK_ACK|"': b'"WA_P0E_IDENTITY_ACK|"',
        b'observed if type(observed) is str and observed in CODES else BRIDGE':
            b'observed if type(observed) is str and observed in CODES | {validation.VALIDATION} else BRIDGE',
    }
    if any(raw.count(old) != 1 for old in replacements):
        raise ValueError(INPUT)
    for old, new in replacements.items():
        raw = raw.replace(old, new)
    bridge = module("_workinants_known_identity_pipe", BRIDGE, raw)
    bridge.CODES.add(protocol.VALIDATION)
    return work, bridge


def capture_child(root, blobs, work, packet, manifest, S):
    name = f"{CHILD}/manifest.json"
    raw = S.read(SCRIPT / "child/manifest.json", 128 * 1024)
    child = S.unique_json(raw)
    work.store(blobs, name, raw, S)
    tools = manifest["tools"]["files_sha256"]
    postgres = {leaf: digest for leaf, digest in tools.items() if leaf.startswith("node_modules/postgres/")}
    prior_child = S.unique_json(blobs[f"{BASIS}/child/manifest.json"])
    S.require(child["schema"] == "workinants.p0e-known-identity-child-source-manifest.v1" and child["author"] == "/root/track_node"
              and child["execution"] == "NOT_RUN" and child["posture"] == "D" and child["assertion_promotions"] == 0
              and child["node"] == prior_child["node"] and child["node"]["sha256"] == tools["node/bin/node"]
              and child["rehearsal_tool_archive_sha256"] == packet["tools"]["sha256"] and len(postgres) == 37
              and S.aggregate(postgres) == packet["known_work"]["driver_sha256"], INPUT)
    compiled = child["compiled"]
    support = child["support_files"]
    S.require(compiled["version"] == "5.9.3" and compiled["compiler_sha256"] == prior_child["compiled"]["compiler_sha256"]
              and set(compiled["files"]) == COMPILED and set(support) == SUPPORT
              and compiled["files"]["proof/confirm-known-provider-account.js"]["sha256"] == ADAPTER_JS_SHA
              and support[ADAPTER_TS]["sha256"] == ADAPTER_TS_SHA
              and support["emit.cjs"] == prior_child["support_files"]["emit.cjs"], INPUT)
    source = child["source_pins"]
    S.require({OWNER_TS, "package-lock.json", "node_modules/typescript/lib/typescript.js", "node_modules/typescript/package.json"}
              <= source.keys() and source[OWNER_TS] == prior_child["source_pins"][OWNER_TS], INPUT)
    for path, digest in source.items():
        if path.startswith(CHILD + "/") and SCRIPT != root / HERE:
            retained = S.read(SCRIPT / path.removeprefix(HERE + "/"), 128 * 1024)
            S.require(S.sha(retained) == digest, INPUT)
        else:
            retained = S.pinned(root, path, digest)
        if not path.startswith("node_modules/"):
            work.store(blobs, path, retained, S)
    runtime = {NODE_MAIN: child["child"], **{f"compiled/{leaf}": pin for leaf, pin in compiled["files"].items()}}
    S.require(runtime == child["runtime_files"] and not (runtime.keys() & support.keys()), INPUT)
    for path, expected in {**runtime, **support}.items():
        S.require(S.valid_name(path), INPUT)
        stored = work.logical_path(path)
        data = S.read(SCRIPT / "child" / stored, 128 * 1024)
        S.require(type(expected) is dict and type(expected.get("bytes")) is int
                  and expected == {"bytes": len(data), "sha256": S.sha(data)}, INPUT)
        work.store(blobs, f"{CHILD}/{stored}", data, S)
    return {"manifest_sha256": S.sha(raw), "adapter_source_sha256": ADAPTER_TS_SHA, "node_sha256": child["node"]["sha256"],
            "runtime_files": runtime, "driver_members": postgres, "driver_sha256": S.aggregate(postgres)}


def compose(root, archive, run_id, *, draft):
    work, bridge = load_work(root)
    old, smoke, renewal, modules, _ = work.compose(root, archive, run_id, draft=True)
    _, packet, blobs, inner, manifest, nested, source8, bundle = old
    basis = modules[0]
    S, P = basis.S, basis.P
    S.require(S.sha(blobs[OWNER]) == OWNER_SHA and S.sha(blobs[BRIDGE]) == BRIDGE_SHA, INPUT)
    for path in AUTHORITY:
        work.store(blobs, path, S.read(root / path, 512 * 1024), S)
    for path in FILES:
        work.store(blobs, f"{HERE}/{path}", S.read(SCRIPT / path, 128 * 1024), S)
    history = fixture.prior(root, blobs, S)
    S.require(fixture.source_projection(blobs[fixture.OLD_SQL]) == blobs[f"{HERE}/seed.sql"], fixture.CODE)
    child = capture_child(root, blobs, work, packet, manifest, S)
    parent = packet.pop("known_work")
    directory = P.SCRATCH / f"wa-cloud-p0e-known-identity-{run_id}"
    pins = {name: S.sha(raw) for name, raw in blobs.items()}
    packet.update(schema=PACKET, status=DRAFT if draft else HELD, source=None if draft else S.verify_committed(root, blobs),
                  source_pins=pins, source_aggregate_sha256=S.aggregate(pins), nested_manifest=P.bind(directory / "run-manifest.json", nested),
                  archive=P.bind(directory / "source8.tar", bundle), known_identity={**child, "status": "NOT_RUN",
                      "prior_owner": parent["prior_owner"], "historic_fixture_and_read": history,
                      "known_account": fixture.ACCOUNT, "role": "wa_app_runtime", "issuer": "wa_context_issuer", "owner": fixture.OWNER,
                      "action": fixture.ACTION, "purpose": fixture.PURPOSE, "fields_sha256": fixture.FIELDS_SHA,
                      "phases": list(protocol.PHASES), "session_seconds": bridge.SESSION_SECONDS, "policy": POLICY,
                      "provider_to_actor_qualified": False, "hosted_identity_qualified": False, "step20_active": False})
    return (directory, packet, blobs, inner, manifest, nested, source8, bundle), (work, bridge, smoke, renewal, modules)


def prepare(root, archive, *, draft):
    prepared, supports = compose(root, archive, str(uuid.uuid4()), draft=draft)
    directory, packet, _, _, _, nested, source8, bundle = prepared
    P, S = supports[-1][0].P, supports[-1][0].S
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
    work, _ = load_work(root)
    _, (basis, _, _) = work.load_smoke(root).mechanism()
    S, P = basis.S, basis.P
    P.private_path(path.parent, file=False)
    raw = S.read(P.private_path(path, file=True))
    packet = S.unique_json(raw)
    S.require(packet["schema"] == PACKET and packet["status"] == (DRAFT if draft else HELD), INPUT)
    prepared, supports = compose(root, Path(packet["tools"]["path"]), packet["run_id"], draft=draft)
    directory, expected, _, _, _, nested, source8, bundle = prepared
    S.require(path == directory / "operation.json" and raw == S.encode(expected), INPUT)
    supports[-1][1].compare_source8(directory, nested, source8, bundle)
    return prepared, supports, raw


def bindings(packet, raw, plan):
    detail = packet["known_identity"]
    return {**plan.review_bindings(packet, raw), "fixture_provenance": detail["historic_fixture_and_read"],
            "manifest_sha256": detail["manifest_sha256"], "node_sha256": detail["node_sha256"],
            "driver_sha256": detail["driver_sha256"], "runtime_files": detail["runtime_files"], "roles": [detail["role"], detail["issuer"]]}


def reviews(directory, packet, raw, modules):
    basis, plan, _ = modules
    S, P = basis.S, basis.P
    details = bindings(packet, raw, plan)
    source, source_sha = P.read_review(directory / "source-review.json", schema=SOURCE_SCHEMA, bindings=details, scopes=SOURCE_SCOPES)
    exact = {**details, "source_review_sha256": source_sha, "daemon": packet["daemon"], "image": packet["image"], "target": packet["target"]}
    literal, literal_sha = P.read_review(directory / "literal-review.json", schema=LITERAL_SCHEMA, bindings=exact, scopes=LITERAL_SCOPES)
    S.require(source["source_author"] == literal["source_author"] == AUTHOR and source["reviewer"] not in AUTHORS
              and literal["reviewer"] not in AUTHORS, INPUT)
    return {"source": source_sha, "literal": literal_sha, "source_reviewer": source["reviewer"], "literal_reviewer": literal["reviewer"]}


READ_PHASES = ("UNBORN", "SEEDED", *protocol.PHASES)
SCOPE_FIELDS = {"fixture", "grants", "distinct_grant_tokens", "restricted_clients"}
GRANT_FIELDS = {"id", "target_id", "target_kind", "role", "issuer", "owner", "action", "purpose", "principal",
                "service_principal_null", "runtime_pid", "runtime_xid", "mutation_xid", "policy", "security_generation",
                "source_generation", "field_count", "fields_sha256", "row_sha256", "immutable_sha256", "revoked_at_ms", "metadata_exact"}
LABEL = re.compile(r"[A-Za-z0-9_./:-]{1,120}")
ID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")


def scope_shape(value, S):
    S.require(type(value) is dict and set(value) == SCOPE_FIELDS and type(value["grants"]) is list and len(value["grants"]) <= 8
              and protocol.integer(value["distinct_grant_tokens"], 0, 8) and protocol.integer(value["restricted_clients"], 0, 8192), STATE)
    known = value["fixture"]
    S.require(known is None or type(known) is dict and set(known) == {"coherent", "xid"}
              and type(known["coherent"]) is bool and protocol.matches(known["xid"], protocol.XID), STATE)
    for grant in value["grants"]:
        S.require(type(grant) is dict and set(grant) == GRANT_FIELDS and protocol.matches(grant["id"], protocol.UUID)
                  and all(protocol.matches(grant[key], ID) for key in ("target_id", "principal"))
                  and all(protocol.matches(grant[key], LABEL) for key in ("target_kind", "role", "issuer", "owner", "action", "purpose", "policy"))
                  and all(protocol.matches(grant[key], protocol.XID) for key in ("runtime_xid", "mutation_xid"))
                  and all(protocol.matches(grant[key], S.HASH) for key in ("fields_sha256", "row_sha256", "immutable_sha256"))
                  and protocol.integer(grant["runtime_pid"], 1, 2**31-1) and protocol.integer(grant["field_count"], 0, 1024)
                  and all(protocol.integer(grant[key], 0, 2**63-1) for key in ("security_generation", "source_generation"))
                  and all(type(grant[key]) is bool for key in ("service_principal_null", "metadata_exact"))
                  and (grant["revoked_at_ms"] is None or protocol.integer(grant["revoked_at_ms"], 10**12, 10**13-1)), STATE)
    return value


def compare(phase, current, previous, node, issuance_xids, S):
    full, scope = current["full42"], current["scope"]
    grants = scope["grants"]
    count = 0 if phase in {"UNBORN", "SEEDED", "INIT"} else 1 if phase == "ACTIVE" else 2
    S.require(scope["restricted_clients"] == 0 and scope["distinct_grant_tokens"] == len(grants) == full[GRANTS]["count"] == count, STATE)
    if phase == "UNBORN":
        S.require(previous is None and scope["fixture"] is None
                  and all(row == {"count": 0, "rows_sha256": S.sha(b"[]")} for row in full.values()), STATE)
        return
    old_full, old_scope = previous["full42"], previous["scope"]
    seed = phase == "SEEDED"
    current_fixture = scope["fixture"]
    S.require(current_fixture is not None and current_fixture["coherent"] is True
              and (seed or current_fixture == old_scope["fixture"]), STATE)
    allowed = set(fixture.TABLES) if seed else {GRANTS} if phase in {"ACTIVE", "BOUND_GRANT_REVOKED"} else set()
    for table, row in full.items():
        before = old_full[table]
        S.require((row["count"] == before["count"] + 1 and row["rows_sha256"] != before["rows_sha256"])
                  if table in allowed else row == before, STATE)
    old_grants = {row["id"]: row for row in old_scope["grants"]}
    by_id = {row["id"]: row for row in grants}
    S.require(len(by_id) == len(grants) and all(by_id.get(key) == row for key, row in old_grants.items()), STATE)
    if phase not in {"ACTIVE", "BOUND_GRANT_REVOKED"}:
        S.require(by_id == old_grants, STATE)
        return
    runtime, issuer, revoked = (node[key] for key in ("runtime", "issuer", "revocation"))
    grant = by_id.get(issuer["grant_id"])
    wanted = {"target_id": fixture.ACCOUNT, "target_kind": fixture.KIND, "role": "wa_app_runtime", "issuer": "wa_context_issuer",
              "owner": fixture.OWNER, "action": fixture.ACTION, "purpose": fixture.PURPOSE, "principal": fixture.USER,
              "service_principal_null": True, "runtime_pid": runtime["pid"], "runtime_xid": runtime["xid"], "policy": POLICY,
              "security_generation": 0, "source_generation": 0, "field_count": 17, "fields_sha256": fixture.FIELDS_SHA, "metadata_exact": True}
    S.require(grant is not None and grant["id"] not in old_grants and all(grant[key] == value for key, value in wanted.items()), STATE)
    if revoked is None:
        S.require(grant["revoked_at_ms"] is None and grant["mutation_xid"] == issuer["xid"], STATE)
    else:
        S.require(grant["mutation_xid"] == revoked["xid"] and grant["revoked_at_ms"] == revoked["revoked_at_ms"]
                  and grant["immutable_sha256"] == revoked["immutable_sha256"], STATE)
    xids = {runtime["xid"], issuer["xid"]} | ({revoked["xid"]} if revoked is not None else set())
    S.require(len(xids) == (2 if revoked is None else 3) and not (xids & (issuance_xids | {current_fixture["xid"]})), STATE)
    issuance_xids.update(xids)


def phase_file(phase, kind):
    return f"known-identity-{phase.lower().replace('_', '-')}-{kind}.json"


def owner_type(root, supports):
    work, bridge, smoke, renewal, modules = supports
    basis, _, two = modules
    S = basis.S

    class Owner(work.owner_type(root, smoke, renewal, modules, protocol)):
        def configure_program(self):
            two.Owner.configure_program(self)
            self.active_node = None
            self.report.update(schema="workinants.cloud-p0e-known-identity-run-evidence.v1", known_identity={
                "status": "NOT_RUN", "phases": {phase: {"status": "NOT_RUN"} for phase in protocol.PHASES},
                "checkpoints": {}, "closure_probes": {}, "bounded_local_binding_observed": False,
                "provider_to_actor_qualified": False, "hosted_identity_qualified": False, "step20_active": False, "assertion_promotions": 0})
            p = self.program
            p.SAFE_FAILURE_CODES |= {INPUT, ENTRY, COPY, CLOSE, STOP, STATE, PARITY, fixture.CODE} | smoke.CODES | bridge.CODES
            stages = {STAGE, f"{STAGE}_FIXTURE", f"NATIVE_{POST}", f"LEDGER_{POST}", "LEDGER_FINGERPRINT_known-identity-after"}
            stages |= {f"{STAGE}_{phase}{suffix}" for phase in READ_PHASES for suffix in ("", "_NODE")}
            p.SAFE_FAILURE_STAGES |= stages | {name + "_CLOSED" for name in stages}
            emit = p.event

            def event(stage, status, **safe):
                emit(stage, status, **safe)
                if (stage, status) == renewal.SEAM:
                    self.report["known_identity"]["status"] = "IN_PROGRESS"
                    self.stage(STAGE)
                    try:
                        self.run_child()
                    except BaseException:
                        self.report["known_identity"]["status"] = "STOPPED"
                        raise

            p.event = event

        @contextmanager
        def closed(self, stage):
            name = stage + "_CLOSED"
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
                seen = self.report.get("backend_closures", [])[before:] == [expected]
                self.report["known_identity"]["closure_probes"][stage] = seen
                if not seen:
                    self.sticky()
                    if completed:
                        raise S.Held(CLOSE)

        def runtime_sources(self):
            plan = self.operation["known_identity"]
            cid, remote = self.resources.cid, bridge.REMOTE
            runtime = {f"{remote}/{leaf}": value for leaf, value in plan["runtime_files"].items()}
            dirs = {str(parent) for path in runtime for parent in PurePosixPath(path).parents if str(parent) not in ("/", "/run")}
            for path in sorted(dirs, key=lambda name: (name.count("/"), name)):
                reply = self.exact_container_exec("--user", "0", cid, "/usr/bin/mkdir", "-m", "0755", "--", path)
                S.require(reply.stdout == b"", COPY)
            for leaf in sorted(plan["runtime_files"]):
                reply = self.exact_container_exec("-i", "--user", "0", cid, "/bin/sh", "-ceu", smoke.COPY,
                    "wa-copy-known-identity", f"{remote}/{leaf}", input=self.blobs[f"{CHILD}/{work.logical_path(leaf)}"])
                S.require(reply.stdout == b"", COPY)
            response = self.exact_container_exec("--user", "0", cid, "/usr/bin/find", remote, "-xdev", "-printf", two.TREE_FORMAT)
            layout = two.validate_inventory(response.stdout, {path: (pin["bytes"], "444") for path, pin in runtime.items()})
            hashes = {path: pin["sha256"] for path, pin in runtime.items()}
            hashes.update({f"/run/wa-f0-tools/{leaf}": digest for leaf, digest in plan["driver_members"].items()})
            hashes[bridge.NODE] = plan["node_sha256"]
            response = self.exact_container_exec("--user", "0", cid, "/usr/bin/sha256sum", "--", *sorted(hashes))
            S.require(response.stdout == "".join(f"{hashes[path]}  {path}\n" for path in sorted(hashes)).encode(), COPY)
            return {**layout, "node_verified": True, "driver_members": 37}

        def observe_identity(self, phase, tables, prior, xids, node=None):
            stage = f"{STAGE}_{phase}"
            self.stage(stage)
            with self.closed(stage):
                full = self.closed_record(work.FULL42)
                scope = self.closed_record(f"{HERE}/observe.sql")
            closed = {"full42_sha256": S.sha(S.encode(full)), "scope_sha256": S.sha(S.encode(scope))}
            try:
                work.full42(full, tables, S)
                closed["full42"] = full
            except S.Held:
                pass
            try:
                closed["scope"] = scope_shape(scope, S)
            except S.Held:
                pass
            checkpoints = self.report["known_identity"]["checkpoints"]
            checkpoints[phase] = {"readback": self.program.write_safe(phase_file(phase, "readback"), closed), "status": "OBSERVED"}
            self.program.save()
            S.require({"full42", "scope"} <= closed.keys(), STATE)
            current = {"full42": full, "scope": scope}
            compare(phase, current, prior, node, xids, S)
            checkpoints[phase]["status"] = "PASS"
            self.program.save()
            return current

        def invoke_identity(self, session, phase, payload):
            stage = f"{STAGE}_{phase}_NODE"
            self.stage(stage)
            state = self.report["known_identity"]["phases"][phase]
            state["status"] = "DISPATCH_PENDING"
            self.program.save()
            with self.closed(stage):
                result = session.advance(phase, payload)
                stopped = result["status"] == "STOPPED"
                if stopped:
                    if result["outcome_unconfirmed"] or not result["pools_closed"]:
                        self.sticky()
                    self.program._required_safety_first_exception(S.Held(STOP), stage)
                state["status"] = "CHILD_TERMINAL_STOP" if stopped else "ACKNOWLEDGED_PENDING_OBSERVATION"
                state["node"] = self.program.write_safe(phase_file(phase, "node"), result)
                self.program.save()
                S.require(not stopped, STOP)
            return result

        def run_child(self):
            p = self.program
            state = self.report["known_identity"]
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
            xids = set()
            current = self.observe_identity("UNBORN", tables, None, xids)
            self.stage(f"{STAGE}_FIXTURE")
            with self.closed(f"{STAGE}_FIXTURE"):
                S.require(self.closed_sql(f"{HERE}/seed.sql") == "", fixture.CODE)
            after_seed = p.collect_native(self.name, f"NATIVE_{POST}", "known-identity-native-after-seed.json")
            S.require(after_seed == native, PARITY)
            current = self.observe_identity("SEEDED", tables, current, xids)
            self.stage(f"{STAGE}_INIT_NODE")
            session = bridge.session_type(self.blobs[bridge.APP_PIPE], root, S, protocol)(self)
            self.active_node = session
            try:
                passwords = p.passwords[self.name]
                app, issuer = passwords["wa_app_runtime"], passwords["wa_context_issuer"]
                S.require(app != issuer and all(protocol.matches(secret, S.HASH) for secret in (app, issuer)), ENTRY)
                for phase in protocol.PHASES:
                    payload = ((json.dumps({"phase": "INIT", "app": app, "issuer": issuer}, separators=(",", ":")) + "\n").encode()
                               if phase == "INIT" else protocol.phase_message(phase))
                    node = self.invoke_identity(session, phase, payload)
                    current = self.observe_identity(phase, tables, current, xids, node)
                    state["phases"][phase]["status"] = "PASS"
                    p.save()
                S.require(session.closed and session.index == len(protocol.PHASES) and not self.transport.unknown, CLOSE)
            except BaseException as error:
                p._required_safety_first_exception(error, self.report["stage"])
                try:
                    session.terminate_unconfirmed()
                except BaseException:
                    pass
                raise
            finally:
                self.active_node = None
            before = p.collect_native(self.name, f"NATIVE_{POST}", "known-identity-native-after.json")
            registration, ledger = p.ledger_observation(migrations[0], POST)
            after = p.collect_native(self.name, f"NATIVE_{POST}", "known-identity-native-after-ledger.json")
            comparisons, evidence = p.compare_ledger(registration, ledger, after)
            fingerprints = p.fingerprints("known-identity-after")
            full8 = p.CATALOG["two"].compare_noop(old_rows, fingerprints)
            S.require(before == after == native and ledger == old_ledger and len(comparisons["checks"]) == 22
                      and full8["all_eight_columns_unchanged"] is True and full8["history_count"] == 2, PARITY)
            state.update(status=PASS, bounded_local_binding_observed=True, container_id=self.resources.cid,
                         volume_created_at=self.resources.volume_birth, post_ledger=p.write_safe("known-identity-ledger.json", evidence),
                         full8=full8, native_sha256=p.digest(after))
            p.event(STAGE, PASS)

        def postchecks(self):
            prepared, fresh, raw = read_closed(root, self.directory / "operation.json", draft=False)
            S.require(raw == self.raw and prepared[1] == self.operation and reviews(self.directory, self.operation, raw, fresh[-1]) == self.reviews, INPUT)
            if self.report["status"] == "PASS_MACHINERY_SUBSET_ONLY":
                state = self.report["known_identity"]
                S.require(state["status"] == PASS and all(row["status"] == "PASS" for row in state["phases"].values())
                          and not self.transport.unknown, CLOSE)
            self.report["immutable_source_postcheck"] = "PASS"
            if self.transport.unknown:
                self.report["postcheck_remote_uncertainty_retained"] = True

    return Owner


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for name in ("prepare", "verify", "execute"):
        cli = commands.add_parser(name)
        cli.add_argument("--tool-archive" if name == "prepare" else "--packet", type=Path, required=True)
        if name == "execute":
            cli.add_argument(EXECUTE, dest="approved", action="store_true")
        else:
            cli.add_argument("--draft", action="store_true")
            cli.add_argument("--draft-checkout", type=Path)
    args = parser.parse_args(argv)
    try:
        draft = getattr(args, "draft", False)
        root = root_path(getattr(args, "draft_checkout", None), draft)
        if args.action == "prepare":
            print(json.dumps(prepare(root, args.tool_archive, draft=draft)))
            return 0
        if args.action == "execute" and not args.approved:
            raise ValueError(STAGE + "_EXPLICIT_EXECUTION_REQUIRED")
        prepared, supports, raw = read_closed(root, args.packet, draft=draft)
        modules = supports[-1]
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
        print(code if type(code) is str and re.fullmatch(r"[A-Z0-9_]{1,100}", code) else STAGE + "_HELD")
        return 1


if __name__ == "__main__":
    sys.exit(main())
