"""Own a fresh reviewed source8 target for the finite AgeGate App ACL controls."""

import argparse
import os
from pathlib import Path
import re
import signal
import sys
from types import ModuleType, SimpleNamespace
import uuid

import agegate_child as child
import agegate_protocol as protocol
import prepare as recipe

ROOT = recipe.ROOT
HERE = Path(__file__).resolve().parent.relative_to(ROOT).as_posix()
CONSENT = "scripts/sql-review/cloud-consent-immutable-v1"
PRIOR = {
    "protocol": "30a4a8f60f78ae5c92c6dc91309c214362562c5ad865908043ddc771248502b2",
    "prepare": "67fc410fe219e559a509175e8ec884cf4954b754ac45ca557ab7d4127e7e647e",
    "child": "044a8fdbebe067252459aa70e9e09f7a228ff4755720e4886346470791a51407",
    "operation": "8dcf9940083d1c3bb4f144fc842ccbab30579f61469017982dc5a0dae74db881",
}
PRIOR_PINS = {f"{CONSENT}/{name}.py": digest for name, digest in PRIOR.items()}
OWN_FILES = ("README.md", "prepare.py", "run.py", "agegate_child.py", "agegate_protocol.py", "test_agegate.py")
SCHEMA = "workinants.cloud-f0-agegate-immutable-owned-operation.v1"
SOURCE_SCHEMA = "workinants.cloud-f0-agegate-immutable-owned-source-review.v1"
LITERAL_SCHEMA = "workinants.cloud-f0-agegate-immutable-owned-literal-review.v1"
SOURCE_AUTHOR = "/root/track_fixture"
EXECUTE = "--execute-reviewed-cloud-f0-agegate-immutable-v1"
STAGE = recipe.STAGE
INPUT = "AGEGATE_OWNER_INPUTS_UNCONFIRMED"
ENTRY = "AGEGATE_FRESH_SOURCE8_UNCONFIRMED"
CLOSED = "AGEGATE_CHILD_RESULT_NOT_CLOSED"
PARITY = "AGEGATE_POST_LEDGER_OR_NATIVE_DRIFT"
POST = "PASS_NATIVE_AND_FULL8_LEDGER_AFTER_AGEGATE"
SOURCE_SCOPES = [
    "exact_source8_and_evidenced_sixread_a_only_fixture",
    "four_known_app_native_table_permission_denials_only",
    "pinned_transport_native_diagnostic_and_closed_observations",
    "exact_full42_fingerprints_zero_grants_and_cleanup",
]
LITERAL_SCOPES = [
    "exact_live_socket_daemon_image_and_fresh_owned_target",
    "source8_tool_archive_identities_and_exact_test_assets",
    "restored_guards_before_actual_app_and_postgres_operations",
    "per_case_client_native_full42_and_full8_ledger_parity",
    "bounded_sanitized_evidence_and_exact_independent_cleanup",
]


def mechanism(root):
    blobs = recipe.checked(root, PRIOR_PINS)
    prior, replaced = {}, {}
    try:
        for alias in PRIOR:
            path = f"{CONSENT}/{alias}.py"
            module = ModuleType(f"_workinants_agegate_prior_{alias}")
            module.__file__ = str(root / path)
            replaced[alias] = sys.modules.get(alias)
            sys.modules[alias] = module
            exec(compile(blobs[path], module.__file__, "exec", dont_inherit=True), module.__dict__)
            prior[alias] = module
    finally:
        for alias, module in replaced.items():
            if module is None:
                del sys.modules[alias]
            else:
                sys.modules[alias] = module
    outcome = SimpleNamespace(**prior)
    return outcome, outcome.operation.mechanism()


def compose(tool_archive, run_id, *, draft=False, root=ROOT):
    prior, (basis, plan, two) = mechanism(root)
    S, P = basis.S, basis.P
    prior_owner = prior.operation
    S.require(prior.protocol.uuid4(run_id), INPUT)
    _, packet, blobs, inner, manifest, nested, files, archive = plan.compose(tool_archive, run_id, draft=True, root=root)
    S.require(prior_owner.owning_seam(blobs[S.STEPS]), INPUT)
    proof, assets = recipe.assemble(root)
    references = {
        **recipe.PINS, **PRIOR_PINS, prior_owner.TWO_ACCEPTED: prior_owner.TWO_ACCEPTED_SHA,
        prior.child.APP_CHILD: prior.child.APP_CHILD_SHA256,
        prior.prepare.APP_TRANSPORT: prior.prepare.PINS[prior.prepare.APP_TRANSPORT],
        prior.prepare.CONTEXT: prior.prepare.PINS[prior.prepare.CONTEXT],
        **{f"{prior_owner.APP_EVIDENCE}/{name}": digest for name, digest in prior_owner.APP_RAW.items()},
        f"{prior_owner.APP_EVIDENCE}/{prior_owner.APP_CLOSURE}": prior_owner.APP_CLOSURE_SHA256,
        f"{prior_owner.APP_EVIDENCE}/{prior_owner.APP_ACCEPTANCE}": prior_owner.APP_ACCEPTANCE_SHA256,
    }
    for name, digest in references.items():
        raw = S.pinned(root, name, digest)
        S.require(name not in blobs or blobs[name] == raw, INPUT)
        blobs[name] = raw
    blobs.update({f"{HERE}/{name}": S.read(root / HERE / name) for name in OWN_FILES})
    app_packet, app_report = prior_owner.prior_app(blobs, S)
    prior_two = S.unique_json(blobs[prior_owner.TWO_ACCEPTED])
    facts = prior_two["actual_evidence"]
    S.require(prior_two["operation_run_id"] == prior_owner.TWO_RUN
              and prior_two["decision"] == "ACCEPT_EXACT_DISPOSABLE_MIGRATION_MACHINERY"
              and prior_two["operator_exit_code"] == 0 and prior_two["assertion_promotions"] == 0
              and facts["immutable_source8_history"] == proof["source8_history_sha256"]
              and facts["genuine_applied_rows"] == 2 and facts["new_ledger_rows_on_repeat"] == 0
              and facts["ledger_columns_fingerprinted"] == 8
              and facts["controlled_cleanup"] == "INDEPENDENT_EXACT_CONTAINER_VOLUME_AND_PRIVATE_ABSENCE"
              and packet["native_expected_sha256"] == recipe.CATALOG_SHA
              and run_id not in (prior_owner.TWO_RUN, prior_owner.APP_RUN)
              and packet["daemon"] == app_packet["daemon"] and packet["image"] == app_packet["image"]
              and all(packet["target"][leaf] != app_packet["target"][leaf] for leaf in ("container_name", "volume_name")),
              INPUT)
    directory = P.SCRATCH / f"wa-cloud-f0-agegate-immutable-{run_id}"
    sources = {name: S.sha(raw) for name, raw in blobs.items()}
    packet.update(
        schema=SCHEMA, status="SOURCE_DRAFT_NOT_RUN" if draft else "HELD_PENDING_EXACT_AGEGATE_REVIEWS",
        source=None if draft else S.verify_committed(root, blobs), source_pins=sources,
        source_aggregate_sha256=S.aggregate(sources), nested_manifest=P.bind(directory / "run-manifest.json", nested),
        archive=P.bind(directory / "source8.tar", archive),
        agegate_immutable={
            "recipe": proof, "recipe_sha256": prepare_hash(proof), "prior_app_cid": app_report["container_id"],
            "prior_app_independent_closure_sha256": prior_owner.APP_CLOSURE_SHA256,
            "prior_two_acceptance_sha256": prior_owner.TWO_ACCEPTED_SHA,
            "status": "NOT_RUN", "active_child_roles": list(child.ACTIVE), "fresh_live_noop_required": True,
        },
    )
    return (directory, packet, blobs, inner, manifest, nested, files, archive), (prior, basis, plan, two), assets


def prepare_hash(proof):
    return recipe.sha(recipe.canonical(proof))


def prepare(tool_archive, draft):
    data, (_, basis, _, _), _ = compose(tool_archive, str(uuid.uuid4()), draft=draft)
    directory, packet, _, _, _, nested, files, archive = data
    P, S = basis.P, basis.S
    directory.mkdir(mode=0o700)
    P.private_path(directory, file=False)
    for leaf, raw in (("run-manifest.json", nested), ("source8.tar", archive), ("operation.json", S.encode(packet))):
        P.write_new(directory / leaf, raw)
    P.write_source(directory / "source8", files)
    return {"packet": str(directory / "operation.json"), "sha256": S.sha(S.encode(packet)), "status": packet["status"]}


def read_closed(path, draft=False):
    prior, (basis, _, _) = mechanism(ROOT)
    S, P = basis.S, basis.P
    P.private_path(path.parent, file=False)
    raw = S.read(P.private_path(path, file=True))
    packet = S.unique_json(raw)
    S.require(packet["schema"] == SCHEMA and packet["status"] == (
        "SOURCE_DRAFT_NOT_RUN" if draft else "HELD_PENDING_EXACT_AGEGATE_REVIEWS"), INPUT)
    data, modules, assets = compose(Path(packet["tools"]["path"]), packet["run_id"], draft=draft)
    directory, reconstructed, _, _, _, nested, files, archive = data
    S.require(path == directory / "operation.json" and raw == S.encode(reconstructed)
              and prior.protocol.uuid4(packet["run_id"]), INPUT)
    modules[2].compare_source8(directory, nested, files, archive)
    return data, modules, raw, assets


def review_bindings(packet, raw, plan):
    details = packet["agegate_immutable"]
    return {
        **plan.review_bindings(packet, raw), "agegate_recipe_sha256": details["recipe_sha256"],
        "sixread_evidence_sha256": recipe.PINS[recipe.SIX_ACCEPTED],
        "agegate_fixture_sql_sha256": details["recipe"]["source_asset_sha256"]["fixture-seed.sql"],
    }


def exact_reviews(directory, packet, raw, modules):
    _, basis, plan, _ = modules
    P, S = basis.P, basis.S
    bindings = review_bindings(packet, raw, plan)
    source, source_sha = P.read_review(directory / "source-review.json", schema=SOURCE_SCHEMA,
                                       bindings=bindings, scopes=SOURCE_SCOPES)
    literal, literal_sha = P.read_review(directory / "literal-review.json", schema=LITERAL_SCHEMA,
                                         bindings={**bindings, "source_review_sha256": source_sha}, scopes=LITERAL_SCOPES)
    S.require(source["source_author"] == literal["source_author"] == SOURCE_AUTHOR
              and source["reviewer"] != SOURCE_AUTHOR and literal["reviewer"] != SOURCE_AUTHOR, INPUT)
    return {"source": source_sha, "literal": literal_sha,
            "source_reviewer": source["reviewer"], "literal_reviewer": literal["reviewer"]}


def owner_type(modules):
    prior, basis, _, two = modules
    S = basis.S

    class Owner(two.Owner):
        root = ROOT

        def __init__(self, data, raw, reviews, assets):
            self.age_assets = assets
            super().__init__(data, raw, reviews)

        def configure_program(self):
            super().configure_program()
            self.report.update(schema="workinants.cloud-f0-agegate-immutable-owned-run-evidence.v1",
                               agegate_immutable={"status": "NOT_RUN", "assertion_promotions": 0})
            p = self.program
            _, adapter = prior.child.supports(self.blobs)
            p.SAFE_FAILURE_CODES |= child.CODES | prior.child.FAILURES | adapter["CLOSED_ERRORS"] | {ENTRY, CLOSED, PARITY}
            p.SAFE_FAILURE_STAGES |= {STAGE, "NATIVE_AGEGATE_AFTER", "LEDGER_AGEGATE_AFTER", "LEDGER_FINGERPRINT_agegate-after"}
            original = p.event

            def observe(stage, status, **safe):
                original(stage, status, **safe)
                if (stage, status) == prior.operation.SEAM:
                    self.report["stage"] = STAGE
                    p.save()
                    try:
                        self.exercise_agegate()
                    except BaseException:
                        state = self.report["agegate_immutable"]
                        if state["status"] in ("NOT_RUN", "IN_PROGRESS"):
                            state["status"] = child.STOP
                        raise

            p.event = observe

        def read_artifact(self, leaf):
            p = self.program
            return S.unique_json(p.closed_bytes(p.OUT / leaf, origin=p.STATE["origins"][leaf])[0])

        def exercise_agegate(self):
            p = self.program
            state = self.report["agegate_immutable"]
            migrations = self.report["migration_results"]
            cid = self.resources.cid
            details = self.operation["agegate_immutable"]
            proof = details["recipe"]
            packet_sha256 = S.sha(self.raw)
            S.require(state["status"] == "NOT_RUN" and not self.transport.unknown and type(cid) is str
                      and re.fullmatch(r"[0-9a-f]{64}", cid) and cid != details["prior_app_cid"]
                      and all(p.STATE.get(key) is True for key in ("first_deploy_closed_success", "finalization_verified",
                                                                   "two_applied_verified", "activated"))
                      and self.report["targets"][self.name]["finalization"] == "PASS"
                      and [record["operation"] for record in migrations] == ["deploy", "status", "deploy"]
                      and migrations[2]["no_pending_message_observed"] is True
                      and all(record["exit_code"] == 0 and record["container_id"] == cid
                              and record["run_id"] == self.operation["run_id"] and record["packet_sha256"] == packet_sha256
                              for record in migrations) and prior.operation.native_proof(self.report["native_results"]), ENTRY)
            native = self.read_artifact("noop-native-before.json")
            ledger = self.read_artifact("noop-ledger-observation.json")
            fingerprints = self.read_artifact("initial-after-noop-fingerprints.json")
            S.require(p.digest(native) == self.report["native_results"]["noop"]["native_sha256"], ENTRY)
            state.update(status="IN_PROGRESS", entered_after_same_live_full8_noop=True,
                         cid=cid, volume_created_at=self.resources.volume_birth)
            p.save()
            reference, result = child.coordinate(self, native, proof, self.age_assets, prior)
            path = reference["path"]
            identity = {
                "schema": protocol.RESULT_SCHEMA, "run_id": self.operation["run_id"], "container_id": cid,
                "volume_created_at": self.resources.volume_birth, "source_commit": self.operation["source"]["commit"],
                "source_tree": self.operation["source"]["tree"], "packet_sha256": packet_sha256,
                "agegate_recipe_sha256": details["recipe_sha256"], "full_native_baseline_sha256": p.digest(native),
                "case_id": recipe.CASE_ID, "assertion_id": recipe.ASSERTION, "case_order": list(recipe.CASES),
            }
            S.require(path == "noop-" + protocol.RESULT_LEAF and self.read_artifact(path) == result
                      and all(result.get(key) == value for key, value in identity.items()), CLOSED)
            state.update(child_status=result["status"], child_receipt=reference, cases_observed=len(result["results"]))
            if result["first_failure"] is not None:
                state["first_failure"] = result["first_failure"]
            if not self.transport.unknown and result["complete_final_client_closure"] is True:
                after = p.collect_native(self.name, "NATIVE_AGEGATE_AFTER", "agegate-native-after.json")
                reg, after_ledger = p.ledger_observation(migrations[0], "AGEGATE_AFTER")
                final = p.collect_native(self.name, "NATIVE_AGEGATE_AFTER", "agegate-native-after-ledger.json")
                checks, evidence = p.compare_ledger(reg, after_ledger, final)
                full8 = p.CATALOG["two"].compare_noop(fingerprints, p.fingerprints("agegate-after"))
                S.require(native == after == final and ledger == after_ledger and len(checks["checks"]) == 22, PARITY)
                p.write_safe("agegate-after-ledger-evidence.json", evidence)
                state.update(postcheck=POST, full8=full8, native_sha256=p.digest(final))
            S.require(not self.transport.unknown and state.get("postcheck") == POST and protocol.child_passes(result, proof), CLOSED)
            state["status"] = protocol.PASS
            p.event(STAGE, protocol.PASS)

        def postchecks(self):
            data, actual, raw, assets = read_closed(self.directory / "operation.json")
            S.require(raw == self.raw and data[1] == self.operation and assets == self.age_assets
                      and exact_reviews(self.directory, self.operation, self.raw, actual) == self.reviews, INPUT)
            self.report["immutable_source_postcheck"] = "PASS"
            if self.transport.unknown:
                self.report["postcheck_remote_uncertainty_retained"] = True
                if self.report["status"] == "PASS_MACHINERY_SUBSET_ONLY":
                    self.program.record_failure("POSTCHECKS", "CLOUD_STICKY_TRANSPORT_UNCERTAINTY")
            if self.report["status"] == "PASS_MACHINERY_SUBSET_ONLY":
                result = self.report["agegate_immutable"]
                S.require(result["status"] == protocol.PASS and result["postcheck"] == POST, CLOSED)

    return Owner


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    actions = cli.add_subparsers(dest="action", required=True)
    p = actions.add_parser("prepare")
    p.add_argument("--draft", action="store_true")
    p.add_argument("--tool-archive", type=Path, required=True)
    v = actions.add_parser("verify")
    v.add_argument("--draft", action="store_true")
    v.add_argument("--packet", type=Path, required=True)
    e = actions.add_parser("execute")
    e.add_argument(EXECUTE, action="store_true", dest="approved")
    e.add_argument("--packet", type=Path, required=True)
    opts = cli.parse_args(argv)
    try:
        if opts.action == "prepare":
            print(recipe.canonical(prepare(opts.tool_archive, opts.draft)).decode())
            return 0
        if opts.action == "verify":
            data, _, raw, _ = read_closed(opts.packet, opts.draft)
            print(recipe.canonical({"state": "HELD_VERIFIED", "sha256": recipe.sha(raw),
                                    "source_files": len(data[1]["source_pins"]), "runtime": "NOT_RUN"}).decode())
            return 0
        recipe.need(opts.approved, "AGEGATE_EXPLICIT_REVIEWED_EXECUTION_REQUIRED")
        data, modules, raw, assets = read_closed(opts.packet)
        _, basis, _, two = modules
        reviews = exact_reviews(data[0], data[1], raw, modules)
        os.umask(0o077)
        basis.P.write_new(data[0] / "attempt.json", basis.S.encode({
            "run_id": data[1]["run_id"], "packet_sha256": basis.S.sha(raw), "reviews": reviews,
        }))
        signal.signal(signal.SIGHUP, two.interrupt)
        signal.signal(signal.SIGTERM, two.interrupt)
        return owner_type(modules)(data, raw, reviews, assets).run()
    except BaseException as error:
        code = getattr(error, "code", None) or str(error)
        safe = code if type(code) is str and re.fullmatch(r"[A-Z0-9_]{1,100}", code) else "AGEGATE_OWNER_UNCONFIRMED"
        print(recipe.canonical({"status": "HELD_OR_STOPPED", "code": safe, "runtime_pass_claimed": False}).decode())
        return 1


if __name__ == "__main__":
    sys.exit(main())
