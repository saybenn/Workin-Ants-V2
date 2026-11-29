"""Bind the finite Consent matching-prefix proof to one fresh owned Cloud target."""

import argparse
from hashlib import sha256
import os
from pathlib import Path
import re
import signal
import stat
import sys
from types import ModuleType
import uuid

import prefix


PACKAGE = Path(__file__).resolve().parent
ROOT = PACKAGE.parents[2]
HERE = "scripts/sql-review/cloud-consent-matching-prefix-v1"
FILES = ("README.md", "run.py", "prefix.py", "test_prefix.py")
LOADER = "scripts/sql-review/cloud-consent-foreign-v1/prior.py"
LOADER_SHA256 = "0f50b3b05330b2946d9cb2f2b7d34be696f3941ab7add313bdd5e3a355f8a70f"
PRIOR = "context/reconciliation/cloud-phase0-evidence/2026-11-27/consent-context-9e65fe19"
PRIOR_RUN = "9e65fe19-d9a3-401a-9fed-afb719a3a9bb"
ACCEPTANCE = "7ca748f16b8292bc8a32d138b76bc17afdfb7a8840389648feb4404d41fb718f"
CLOSURE = "f4128bea58784c8fb678849cf719bdf00245f3d85e44ce686cb08a37a40e2193"
BASE_SCHEMA = "workinants.cloud-f0-consent-matching-prefix-"
SCHEMA = BASE_SCHEMA + "operation.v1"
AUTHOR = "/root/age_consent_entry"
EXECUTE = "--execute-reviewed-cloud-f0-consent-matching-prefix-v1"
HELD = "HELD_PENDING_EXACT_MATCHING_PREFIX_REVIEWS"
ENTRY = "CONSENT_MATCHING_PREFIX_FRESH_SOURCE8_UNCONFIRMED"
PARITY = "CONSENT_MATCHING_PREFIX_POST_LEDGER_DRIFT"
CHILD = "CONSENT_MATCHING_PREFIX_CHILD_NOT_CLOSED"
POST = "PASS_NATIVE_AND_FULL8_LEDGER_AFTER_CONSENT_MATCHING_PREFIX"
SOURCE_SCOPES = ["accepted_unchanged_source8_and_predecessor_closure", "one_matching_nonempty_synthetic_prefix",
                 "unchanged_three_exact_issuer_scopes_and_explicit_rollback", "zero_assertion_promotions_and_exact_observation"]
LITERAL_SCOPES = ["exact_daemon_image_and_fresh_owned_target", "exact_committed_sources_and_literal_three_grants",
                  "restricted_app_and_separate_issuer_and_observer", "complete_post_rollback_ledger_and_resource_closure"]


def predecessor(root):
    path = root / LOADER
    before = path.lstat()
    if path.resolve(strict=True) != path or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > 16384:
        raise ValueError(prefix.INPUT)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        opened = os.fstat(stream.fileno())
        raw = stream.read(16385)
        after = os.fstat(stream.fileno())
    if not before == opened == after == path.lstat() or len(raw) != before.st_size or sha256(raw).hexdigest() != LOADER_SHA256:
        raise ValueError(prefix.INPUT)
    loader = ModuleType("_workinants_matching_consent_predecessor")
    loader.__file__ = str(path)
    exec(compile(raw, loader.__file__, "exec", dont_inherit=True), loader.__dict__)
    return loader.modules(root)


def compose(root, tool_archive, run_id, fixture_id, *, draft):
    old = predecessor(root)
    protocol = old.protocol
    protocol.require(protocol.uuid4(run_id) and protocol.uuid4(fixture_id)
                     and len({run_id, fixture_id, PRIOR_RUN}) == 3, prefix.INPUT)
    underlying, (basis, plan, two), _ = old.operation.compose(tool_archive, run_id, fixture_id, draft=True)
    _, packet, blobs, inner, manifest, nested, files, archive = underlying
    S, P = basis.S, basis.P
    recipe, assets = prefix.assemble(fixture_id, root, old)
    prior_acceptance, prior_closure = (f"{PRIOR}/{name}.json" for name in ("acceptance", "independent-closure"))
    pins = {**recipe["source_pins"], LOADER: LOADER_SHA256, prior_acceptance: ACCEPTANCE, prior_closure: CLOSURE}
    for name, digest in pins.items():
        raw = S.pinned(root, name, digest)
        S.require(name not in blobs or blobs[name] == raw, prefix.INPUT)
        blobs[name] = raw
    accepted, closure = (S.unique_json(blobs[key]) for key in (prior_acceptance, prior_closure))
    S.require(accepted["run_id"] == closure["run_id"] == PRIOR_RUN
              and accepted["status"] == closure["status"] == old.child.PASS
              and accepted["operator_exit_code"] == closure["operator_exit_code"] == 0
              and accepted["independent_closure_sha256"] == CLOSURE and closure["evidence_complete"] is True
              and accepted["cleanup_verified"] is closure["cleanup_verified"] is True
              and accepted["container_id"] == closure["container_id"] and accepted["scope"] == closure["scope"]
              and accepted["scope"]["consent_positive_paths_qualified"] is False, prefix.INPUT)
    S.require(draft or PACKAGE == root / HERE, prefix.INPUT)
    blobs.update({f"{HERE}/{leaf}": S.read(PACKAGE / leaf) for leaf in FILES})
    directory = P.SCRATCH / f"wa-cloud-f0-consent-matching-prefix-{run_id}"
    sources = {name: S.sha(raw) for name, raw in blobs.items()}
    previous_scope = packet.pop("consent_context_adversarial")
    packet.update(schema=SCHEMA, status="SOURCE_DRAFT_NOT_RUN" if draft else HELD,
                  source=None if draft else S.verify_committed(root, blobs), source_pins=sources,
                  source_aggregate_sha256=S.aggregate(sources),
                  nested_manifest=P.bind(directory / "run-manifest.json", nested), archive=P.bind(directory / "source8.tar", archive))
    packet[prefix.STATE_KEY] = {
        "recipe": recipe, "recipe_sha256": S.sha(protocol.canonical(recipe)), "status": "NOT_RUN",
        "active_child_roles": list(old.child.ROLES), "prior_app_cid": previous_scope["prior_app_cid"],
        "prior_consent_cid": accepted["container_id"], "prior_consent_acceptance_sha256": ACCEPTANCE,
        "prior_consent_closure_sha256": CLOSURE, "fresh_live_noop_required": True,
        "assertion_promotions": 0, "step20_activated": False,
    }
    return (directory, packet, blobs, inner, manifest, nested, files, archive), (old, basis, plan, two), assets


def prepare(root, archive, *, draft):
    prepared, (_, basis, _, _), _ = compose(root, archive, str(uuid.uuid4()), str(uuid.uuid4()), draft=draft)
    directory, packet, _, _, _, nested, files, source_tar = prepared
    P, S = basis.P, basis.S
    directory.mkdir(mode=0o700)
    P.private_path(directory, file=False)
    for leaf, raw in (("run-manifest.json", nested), ("source8.tar", source_tar), ("operation.json", S.encode(packet))):
        P.write_new(directory / leaf, raw)
    P.write_source(directory / "source8", files)
    return {"packet": str(directory / "operation.json"), "sha256": S.sha(S.encode(packet)), "runtime": "NOT_RUN",
            "source_files": len(packet["source_pins"]), "status": packet["status"]}


def read_closed(root, path, *, draft=False):
    old = predecessor(root)
    basis, _, _ = old.operation.mechanism()
    S, P = basis.S, basis.P
    P.private_path(path.parent, file=False)
    raw = S.read(P.private_path(path, file=True))
    value = S.unique_json(raw)
    S.require(value["schema"] == SCHEMA and value["status"] == ("SOURCE_DRAFT_NOT_RUN" if draft else HELD), prefix.INPUT)
    prepared, modules, assets = compose(root, Path(value["tools"]["path"]), value["run_id"],
                                         value[prefix.STATE_KEY]["recipe"]["fixture_run_id"], draft=draft)
    directory, packet, _, _, _, nested, files, archive = prepared
    S.require(path == directory / "operation.json" and raw == S.encode(packet), prefix.INPUT)
    modules[2].compare_source8(directory, nested, files, archive)
    return prepared, modules, raw, assets


def review_bindings(packet, raw, plan):
    details = packet[prefix.STATE_KEY]
    return {**plan.review_bindings(packet, raw), "consent_matching_recipe_sha256": details["recipe_sha256"],
            "fixture_run_id": details["recipe"]["fixture_run_id"], "prior_consent_acceptance_sha256": ACCEPTANCE,
            "prior_consent_closure_sha256": CLOSURE}


def reviews(directory, packet, raw, modules):
    _, basis, plan, _ = modules
    P, S = basis.P, basis.S
    bindings = review_bindings(packet, raw, plan)
    source, source_sha = P.read_review(directory / "source-review.json", schema=BASE_SCHEMA + "source-review.v1",
                                       bindings=bindings, scopes=SOURCE_SCOPES)
    literal, literal_sha = P.read_review(directory / "literal-review.json", schema=BASE_SCHEMA + "literal-review.v1",
                                         bindings={**bindings, "source_review_sha256": source_sha}, scopes=LITERAL_SCOPES)
    S.require(source["source_author"] == literal["source_author"] == AUTHOR
              and all(item["reviewer"] not in {AUTHOR, "/root"} for item in (source, literal)), prefix.INPUT)
    return {"source": source_sha, "literal": literal_sha, "source_reviewer": source["reviewer"],
            "literal_reviewer": literal["reviewer"]}


def owning_type(root, modules):
    old, basis, _, two = modules
    S = basis.S

    class Owner(two.Owner):
        def __init__(self, prepared, raw, allowed, assets):
            self.root = root
            self.matching_assets = assets
            super().__init__(prepared, raw, allowed)

        def configure_program(self):
            super().configure_program()
            self.report.update(schema=BASE_SCHEMA + "run-evidence.v1")
            self.report[prefix.STATE_KEY] = {"status": "NOT_RUN", "assertion_promotions": 0}
            p = self.program
            _, adapter = old.child.supports(self.blobs)
            p.SAFE_FAILURE_CODES |= old.child.FAILURES | adapter["CLOSED_ERRORS"] | {prefix.INPUT, ENTRY, PARITY, CHILD}
            p.SAFE_FAILURE_STAGES |= {prefix.STAGE, "NATIVE_CONSENT_AFTER", "LEDGER_CONSENT_AFTER", "LEDGER_FINGERPRINT_consent-after"}
            original = p.event

            def observe(stage, status, **safe):
                original(stage, status, **safe)
                if (stage, status) == old.operation.SEAM:
                    self.report["stage"] = prefix.STAGE
                    p.save()
                    try:
                        self.matching_prefix()
                    except BaseException:
                        state = self.report[prefix.STATE_KEY]
                        if state["status"] in ("NOT_RUN", "IN_PROGRESS"):
                            state["status"] = old.child.STOP
                        raise

            p.event = observe

        def artifact(self, leaf):
            p = self.program
            return S.unique_json(p.closed_bytes(p.OUT / leaf, origin=p.STATE["origins"][leaf])[0])

        def matching_prefix(self):
            p = self.program
            state, details = self.report[prefix.STATE_KEY], self.operation[prefix.STATE_KEY]
            migrations, cid = self.report["migration_results"], self.resources.cid
            S.require(state["status"] == "NOT_RUN" and not self.transport.unknown and type(cid) is str
                      and re.fullmatch(r"[0-9a-f]{64}", cid) and cid not in (details["prior_app_cid"], details["prior_consent_cid"])
                      and all(p.STATE.get(key) is True for key in ("first_deploy_closed_success", "finalization_verified",
                                                                   "two_applied_verified", "activated"))
                      and self.report["targets"][self.name]["finalization"] == "PASS"
                      and [row["operation"] for row in migrations] == ["deploy", "status", "deploy"]
                      and migrations[2]["no_pending_message_observed"] is True
                      and all(row["exit_code"] == 0 and row["container_id"] == cid
                              and row["run_id"] == self.operation["run_id"] and row["packet_sha256"] == S.sha(self.raw)
                              for row in migrations) and old.operation.native_proof(self.report["native_results"]), ENTRY)
            native = self.artifact("noop-native-before.json")
            ledger = self.artifact("noop-ledger-observation.json")
            fingerprint = self.artifact("initial-after-noop-fingerprints.json")
            S.require(p.digest(native) == self.report["native_results"]["noop"]["native_sha256"], ENTRY)
            state.update(status="IN_PROGRESS", cid=cid, volume_created_at=self.resources.volume_birth,
                         entered_after_same_live_full8_noop=True)
            p.save()
            recipe = details["recipe"]
            reference, result = prefix.coordinate(self, native, recipe, self.matching_assets, old)
            S.require(reference["path"] == "noop-" + prefix.LEAF and self.artifact(reference["path"]) == result
                      and all(result.get(key) == value for key, value in prefix.identity(self, native, recipe, old).items()), CHILD)
            state.update(child_status=result["status"], child_receipt=reference, first_failure=result["first_failure"])
            if not self.transport.unknown and result["complete_final_client_closure"] is True:
                after = p.collect_native(self.name, "NATIVE_CONSENT_AFTER", "consent-native-after.json")
                registration, ledger_after = p.ledger_observation(migrations[0], "CONSENT_AFTER")
                final = p.collect_native(self.name, "NATIVE_CONSENT_AFTER", "consent-native-after-ledger.json")
                checks, evidence = p.compare_ledger(registration, ledger_after, final)
                S.require(native == after == final and ledger == ledger_after and len(checks["checks"]) == 22, PARITY)
                full8 = p.CATALOG["two"].compare_noop(fingerprint, p.fingerprints("consent-after"))
                p.write_safe("consent-after-ledger-evidence.json", evidence)
                state.update(postcheck=POST, full8=full8, native_sha256=p.digest(final))
            S.require(not self.transport.unknown and state.get("postcheck") == POST and prefix.passes(result, recipe, old), CHILD)
            state["status"] = prefix.PASS
            p.event(prefix.STAGE, prefix.PASS)

        def postchecks(self):
            prepared, actual, raw, assets = read_closed(root, self.directory / "operation.json")
            S.require(raw == self.raw and prepared[1] == self.operation and assets == self.matching_assets
                      and reviews(self.directory, self.operation, self.raw, actual) == self.reviews, prefix.INPUT)
            self.report["immutable_source_postcheck"] = "PASS"
            if self.transport.unknown:
                self.report["postcheck_remote_uncertainty_retained"] = True
                if self.report["status"] == "PASS_MACHINERY_SUBSET_ONLY":
                    self.program.record_failure("POSTCHECKS", "CLOUD_STICKY_TRANSPORT_UNCERTAINTY")
            if self.report["status"] == "PASS_MACHINERY_SUBSET_ONLY":
                state = self.report[prefix.STATE_KEY]
                S.require(state["status"] == prefix.PASS and state["postcheck"] == POST, CHILD)

    return Owner


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    for mode in ("prepare", "verify"):
        command = modes.add_parser(mode)
        command.add_argument("--draft", action="store_true")
        command.add_argument("--source-root", type=Path)
        command.add_argument("--tool-archive" if mode == "prepare" else "--packet", type=Path, required=True)
    execute = modes.add_parser("execute")
    execute.add_argument("--packet", type=Path, required=True)
    execute.add_argument(EXECUTE, action="store_true", dest="approved")
    options = parser.parse_args(argv)
    try:
        draft, root = getattr(options, "draft", False), getattr(options, "source_root", None)
        if root is not None and not draft:
            raise ValueError(prefix.INPUT)
        root = (root or ROOT).resolve(strict=True)
        if options.mode == "prepare":
            record = prepare(root, options.tool_archive, draft=draft)
        else:
            if options.mode == "execute" and not options.approved:
                raise ValueError("CONSENT_MATCHING_PREFIX_EXPLICIT_REVIEWED_EXECUTION_REQUIRED")
            prepared, modules, raw, assets = read_closed(root, options.packet, draft=draft)
            if options.mode == "execute":
                directory, packet = prepared[:2]
                _, basis, _, two = modules
                approved = reviews(directory, packet, raw, modules)
                os.umask(0o077)
                basis.P.write_new(directory / "attempt.json", basis.S.encode({
                    "run_id": packet["run_id"], "packet_sha256": basis.S.sha(raw), "reviews": approved,
                }))
                signal.signal(signal.SIGHUP, two.interrupt)
                signal.signal(signal.SIGTERM, two.interrupt)
                return owning_type(root, modules)(prepared, raw, approved, assets).run()
            record = {"state": "HELD_VERIFIED", "sha256": sha256(raw).hexdigest(), "runtime": "NOT_RUN"}
        print(predecessor(root).protocol.canonical(record).decode())
        return 0
    except BaseException as error:
        code = getattr(error, "code", None) or str(error)
        safe = code if type(code) is str and re.fullmatch(r"[A-Z0-9_]{1,100}", code) else prefix.INPUT
        print(safe)
        return 1


if __name__ == "__main__":
    sys.exit(main())
