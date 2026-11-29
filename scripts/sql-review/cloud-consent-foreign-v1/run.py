"""Own the exact fresh Cloud source8 target for the foreign Consent matrix."""

import argparse
import os
from pathlib import Path
import re
import signal
import sys
import uuid

import foreign_child as child
import foreign_protocol as protocol
import prepare as recipe
import prior

ROOT = prior.ROOT
HERE = prior.HERE
OWN_FILES = ("README.md", "guard_reference.json", "prepare.py", "prior.py", "run.py",
             "foreign_protocol.py", "foreign_child.py", "test_foreign.py")
SCHEMA = "workinants.cloud-f0-consent-foreign-owned-operation.v1"
SOURCE_SCHEMA = "workinants.cloud-f0-consent-foreign-owned-source-review.v1"
LITERAL_SCHEMA = "workinants.cloud-f0-consent-foreign-owned-literal-review.v1"
SOURCE_AUTHOR = "/root/track_fixture"
EXECUTE = "--execute-reviewed-cloud-f0-consent-foreign-v1"
INPUT = "FOREIGN_OWNER_INPUTS_UNCONFIRMED"
ENTRY = "FOREIGN_FRESH_SOURCE8_UNCONFIRMED"
CLOSED = "FOREIGN_CHILD_RESULT_NOT_CLOSED"
PARITY = "FOREIGN_POST_LEDGER_OR_NATIVE_DRIFT"
POST = "PASS_NATIVE_AND_FULL8_LEDGER_AFTER_FOREIGN_CONSENT"
SOURCE_SCOPES = [
    "immutable_source8_and_accepted_cloud_consent_transport",
    "ten_independent_foreign_consent_factors_and_pg17_strict_source",
    "two_synthetic_identities_and_exact_thirty_one_issuer_grants",
    "full42_per_case_closed_native_and_ledger_parity",
]
LITERAL_SCOPES = [
    "exact_live_socket_daemon_image_and_fresh_owned_target",
    "exact_source8_tool_archive_and_foreign_consent_recipe",
    "actual_app_issuer_and_separate_read_only_native_observers",
    "post_case_full42_native_and_ledger_parity",
    "bounded_sanitized_evidence_and_exact_independent_cleanup",
]


def compose(tool_archive, run_id, fixture_id, *, draft=False, root=ROOT, loaded=None):
    old = loaded or prior.modules(root)
    prior_run = "9e65fe19-d9a3-401a-9fed-afb719a3a9bb"
    protocol.need(old.protocol.uuid4(run_id) and old.protocol.uuid4(fixture_id)
                  and run_id != fixture_id and prior_run not in (run_id, fixture_id), INPUT)
    underlying, (basis, plan, two), _ = old.operation.compose(tool_archive, run_id, fixture_id, draft=True)
    _, packet, blobs, inner, manifest, nested, files, archive = underlying
    S, P = basis.S, basis.P
    preceding_scope = packet.pop("consent_context_adversarial")
    proof, assets = recipe.assemble(fixture_id, root=root, basis=old)
    for name, digest in proof["source_pins"].items():
        raw = S.pinned(root, name, digest)
        S.require(name not in blobs or blobs[name] == raw, INPUT)
        blobs[name] = raw
    blobs.update({f"{HERE}/{name}": S.read(root / HERE / name) for name in OWN_FILES})
    S.require(S.sha(blobs[f"{HERE}/{recipe.REFERENCE}"]) == proof["guard_reference_sha256"], INPUT)
    directory = P.SCRATCH / f"wa-cloud-f0-consent-foreign-{run_id}"
    source_pins = {name: S.sha(raw) for name, raw in blobs.items()}
    packet.update(
        schema=SCHEMA, status="SOURCE_DRAFT_NOT_RUN" if draft else "HELD_PENDING_EXACT_FOREIGN_CONSENT_REVIEWS",
        source=None if draft else S.verify_committed(root, blobs), source_pins=source_pins,
        source_aggregate_sha256=S.aggregate(source_pins), nested_manifest=P.bind(directory / "run-manifest.json", nested),
        archive=P.bind(directory / "source8.tar", archive),
        consent_foreign={
            "recipe": proof, "recipe_sha256": protocol.sha(protocol.canonical(proof)), "status": "NOT_RUN",
            "active_child_roles": list(old.child.ROLES), "prior_app_cid": preceding_scope["prior_app_cid"],
            "prior_consent_context_acceptance_sha256": recipe.PINS[recipe.PRIOR_ACCEPTANCE],
            "prior_consent_context_closure_sha256": recipe.PINS[recipe.PRIOR_CLOSURE],
            "fresh_live_noop_required": True,
        },
    )
    return (directory, packet, blobs, inner, manifest, nested, files, archive), (old, basis, plan, two), assets


def prepare(tool_archive, draft=False):
    prepared, (_, basis, _, _), _ = compose(tool_archive, str(uuid.uuid4()), str(uuid.uuid4()), draft=draft)
    directory, packet, _, _, _, nested, files, archive = prepared
    P, S = basis.P, basis.S
    directory.mkdir(mode=0o700)
    P.private_path(directory, file=False)
    for leaf, raw in (("run-manifest.json", nested), ("source8.tar", archive), ("operation.json", S.encode(packet))):
        P.write_new(directory / leaf, raw)
    P.write_source(directory / "source8", files)
    return {"packet": str(directory / "operation.json"), "sha256": S.sha(S.encode(packet)), "status": packet["status"]}


def read_closed(path, draft=False):
    old = prior.modules(ROOT)
    basis, _, _ = old.operation.mechanism()
    S, P = basis.S, basis.P
    P.private_path(path.parent, file=False)
    raw = S.read(P.private_path(path, file=True))
    value = S.unique_json(raw)
    S.require(value["schema"] == SCHEMA and value["status"] == (
        "SOURCE_DRAFT_NOT_RUN" if draft else "HELD_PENDING_EXACT_FOREIGN_CONSENT_REVIEWS"), INPUT)
    prepared, modules, assets = compose(Path(value["tools"]["path"]), value["run_id"],
                                         value["consent_foreign"]["recipe"]["fixture_run_id"], draft=draft, loaded=old)
    directory, packet, _, _, _, nested, files, archive = prepared
    S.require(path == directory / "operation.json" and raw == S.encode(packet), INPUT)
    modules[2].compare_source8(directory, nested, files, archive)
    return prepared, modules, raw, assets


def review_bindings(packet, raw, plan):
    details = packet["consent_foreign"]
    return {
        **plan.review_bindings(packet, raw), "consent_recipe_sha256": details["recipe_sha256"],
        "fixture_run_id": details["recipe"]["fixture_run_id"],
        "predecessor_consent_acceptance_sha256": details["prior_consent_context_acceptance_sha256"],
        "pg17_strict_reference_sha256": details["recipe"]["guard_reference_sha256"],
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
    old, basis, _, two = modules
    S = basis.S

    class Owner(two.Owner):
        root = ROOT

        def __init__(self, prepared, raw, reviews, assets):
            self.foreign_assets = assets
            super().__init__(prepared, raw, reviews)

        def configure_program(self):
            super().configure_program()
            self.report.update(schema="workinants.cloud-f0-consent-foreign-owned-run-evidence.v1",
                               consent_foreign={"status": "NOT_RUN", "assertion_promotions": 0})
            p = self.program
            _, adapter = old.child.supports(self.blobs)
            p.SAFE_FAILURE_CODES |= child.CODES | old.child.FAILURES | adapter["CLOSED_ERRORS"] | {ENTRY, CLOSED, PARITY}
            p.SAFE_FAILURE_STAGES |= {protocol.STAGE, "NATIVE_FOREIGN_AFTER", "LEDGER_FOREIGN_AFTER",
                                      "LEDGER_FINGERPRINT_foreign-after"}
            original = p.event

            def observe(stage, status, **safe):
                original(stage, status, **safe)
                if (stage, status) == old.operation.SEAM:
                    self.report["stage"] = protocol.STAGE
                    p.save()
                    try:
                        self.exercise_foreign()
                    except BaseException:
                        state = self.report["consent_foreign"]
                        if state["status"] in ("NOT_RUN", "IN_PROGRESS"):
                            state["status"] = protocol.STOP
                        raise

            p.event = observe

        def artifact(self, leaf):
            p = self.program
            return S.unique_json(p.closed_bytes(p.OUT / leaf, origin=p.STATE["origins"][leaf])[0])

        def exercise_foreign(self):
            p = self.program
            state = self.report["consent_foreign"]
            migrations = self.report["migration_results"]
            cid = self.resources.cid
            details = self.operation["consent_foreign"]
            proof = details["recipe"]
            packet_sha = S.sha(self.raw)
            S.require(state["status"] == "NOT_RUN" and not self.transport.unknown and type(cid) is str
                      and re.fullmatch(r"[0-9a-f]{64}", cid) and cid != details["prior_app_cid"]
                      and all(p.STATE.get(key) is True for key in ("first_deploy_closed_success", "finalization_verified",
                                                                   "two_applied_verified", "activated"))
                      and self.report["targets"][self.name]["finalization"] == "PASS"
                      and [row["operation"] for row in migrations] == ["deploy", "status", "deploy"]
                      and migrations[2]["no_pending_message_observed"] is True
                      and all(row["exit_code"] == 0 and row["container_id"] == cid
                              and row["run_id"] == self.operation["run_id"] and row["packet_sha256"] == packet_sha
                              for row in migrations) and old.operation.native_proof(self.report["native_results"]), ENTRY)
            native = self.artifact("noop-native-before.json")
            ledger = self.artifact("noop-ledger-observation.json")
            fingerprints = self.artifact("initial-after-noop-fingerprints.json")
            S.require(p.digest(native) == self.report["native_results"]["noop"]["native_sha256"], ENTRY)
            state.update(status="IN_PROGRESS", cid=cid, volume_created_at=self.resources.volume_birth,
                         entered_after_same_live_full8_noop=True)
            p.save()
            reference, result = child.coordinate(self, native, proof, self.foreign_assets, old)
            path = reference["path"]
            identity = {
                "schema": protocol.RESULT_SCHEMA, "run_id": self.operation["run_id"], "container_id": cid,
                "volume_created_at": self.resources.volume_birth, "source_commit": self.operation["source"]["commit"],
                "source_tree": self.operation["source"]["tree"], "packet_sha256": packet_sha,
                "fixture_run_id": proof["fixture_run_id"], "consent_recipe_sha256": details["recipe_sha256"],
                "full_native_baseline_sha256": p.digest(native), "case_id": protocol.CASE_ID,
                "assertion_id": protocol.ASSERTION, "case_order": list(protocol.CASES),
            }
            S.require(path == "noop-" + protocol.RESULT_LEAF and self.artifact(path) == result
                      and all(result.get(key) == value for key, value in identity.items()), CLOSED)
            state.update(child_status=result["status"], child_receipt=reference, cases_observed=len(result["results"]))
            if result["first_failure"] is not None:
                state["first_failure"] = result["first_failure"]
            if not self.transport.unknown and result["complete_final_client_closure"] is True:
                after = p.collect_native(self.name, "NATIVE_FOREIGN_AFTER", "foreign-native-after.json")
                reg, after_ledger = p.ledger_observation(migrations[0], "FOREIGN_AFTER")
                final = p.collect_native(self.name, "NATIVE_FOREIGN_AFTER", "foreign-native-after-ledger.json")
                checks, evidence = p.compare_ledger(reg, after_ledger, final)
                full8 = p.CATALOG["two"].compare_noop(fingerprints, p.fingerprints("foreign-after"))
                S.require(native == after == final and ledger == after_ledger and len(checks["checks"]) == 22, PARITY)
                p.write_safe("foreign-after-ledger-evidence.json", evidence)
                state.update(postcheck=POST, full8=full8, native_sha256=p.digest(final))
            S.require(not self.transport.unknown and state.get("postcheck") == POST
                      and protocol.passes(result, proof, old.protocol), CLOSED)
            state["status"] = protocol.PASS
            p.event(protocol.STAGE, protocol.PASS)

        def postchecks(self):
            prepared, modules, raw, assets = read_closed(self.directory / "operation.json")
            S.require(raw == self.raw and prepared[1] == self.operation and assets == self.foreign_assets
                      and exact_reviews(self.directory, self.operation, self.raw, modules) == self.reviews, INPUT)
            self.report["immutable_source_postcheck"] = "PASS"
            if self.transport.unknown:
                self.report["postcheck_remote_uncertainty_retained"] = True
                if self.report["status"] == "PASS_MACHINERY_SUBSET_ONLY":
                    self.program.record_failure("POSTCHECKS", "CLOUD_STICKY_TRANSPORT_UNCERTAINTY")
            if self.report["status"] == "PASS_MACHINERY_SUBSET_ONLY":
                state = self.report["consent_foreign"]
                S.require(state["status"] == protocol.PASS and state["postcheck"] == POST, CLOSED)

    return Owner


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    actions = cli.add_subparsers(dest="mode", required=True)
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
        if opts.mode == "prepare":
            print(protocol.canonical(prepare(opts.tool_archive, opts.draft)).decode())
            return 0
        if opts.mode == "verify":
            prepared, _, raw, _ = read_closed(opts.packet, opts.draft)
            print(protocol.canonical({"state": "HELD_VERIFIED", "sha256": protocol.sha(raw),
                                      "source_files": len(prepared[1]["source_pins"]), "runtime": "NOT_RUN"}).decode())
            return 0
        protocol.need(opts.approved, "FOREIGN_EXPLICIT_REVIEWED_EXECUTION_REQUIRED")
        prepared, modules, raw, assets = read_closed(opts.packet)
        _, basis, _, two = modules
        reviews = exact_reviews(prepared[0], prepared[1], raw, modules)
        os.umask(0o077)
        basis.P.write_new(prepared[0] / "attempt.json", basis.S.encode({
            "run_id": prepared[1]["run_id"], "packet_sha256": basis.S.sha(raw), "reviews": reviews,
        }))
        signal.signal(signal.SIGHUP, two.interrupt)
        signal.signal(signal.SIGTERM, two.interrupt)
        return owner_type(modules)(prepared, raw, reviews, assets).run()
    except BaseException as error:
        code = getattr(error, "code", None) or str(error)
        safe = code if type(code) is str and re.fullmatch(r"[A-Z0-9_]{1,100}", code) else "FOREIGN_OWNER_UNCONFIRMED"
        print(protocol.canonical({"status": "HELD_OR_STOPPED", "code": safe, "runtime_pass_claimed": False}).decode())
        return 1


if __name__ == "__main__":
    sys.exit(main())
