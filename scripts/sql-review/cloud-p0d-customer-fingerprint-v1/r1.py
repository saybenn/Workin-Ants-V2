"""Restrict the accepted App source8 coordinator to its exact R1 fixture."""

from copy import deepcopy
from pathlib import Path
import sys
from types import ModuleType

BASE = "scripts/sql-review/cloud-app-source8-v1"
FIXTURE = "review-output/app-write-two-guard-observation-v2"
NAME = "genuine-sh004-effect-insert"
PASS = "PASS_R1_FIXTURE_ONLY"
SCHEMA = "workinants.cloud-p0d-customer-fingerprint-r1-evidence.v1"
CODE = "P0D_CUSTOMER_FINGERPRINT_R1_NOT_PROVEN"
LIBRARIES = {
    f"{BASE}/prepare.py": "dbf87fb16feb9c2495cffcfe3b9db25831fa48ce071c157656bd7fb5ba979be8",
    f"{BASE}/host_session.py": "0149b82add667b485a2d6e044ee252f5f30add8db8ea87df9147cf9181fe3757",
    f"{BASE}/app_child.py": "5f3a616745ba26ad6baae8266bbb254b4d791510289a1ba290bb30002fc5acfc",
}
SUPPORT = (
    "scripts/sql-review/run-app-write-two-unexpected-diagnostic-v3.py",
    "scripts/app_write_two_unexpected_diagnostic_v3_protocol.py",
    "scripts/sql-review/run-context-control-rehearsal.py",
    "scripts/sql-review/run-scoped-read-companion-rehearsal.py",
    "scripts/sql-review/collect_native_catalog.sql",
    "review-output/foundation-application.review.sql",
    "review-output/runtime-lease-branch-v1/history-source-artifact/migrations/20261120000100_f0_runtime_lease_branch_v1/migration.sql",
    *(f"{FIXTURE}/{leaf}" for leaf in ("fixtures.json", "independent-user-fixtures.sql", "user-coherence-observe.sql",
        "complete-state-observe.sql", "source-customer-observe.sql", "effect-coherence-observe.sql", "exact-fixture-restore.sql", NAME + ".sql")),
)


def load(root, blobs, S):
    """Port the one coordinator-selection boundary using the reviewed bytes."""
    modules = {}
    prior = {}
    identity = object()
    try:
        for name, digest in LIBRARIES.items():
            raw = blobs[name]
            leaf = Path(name).stem
            S.require(S.sha(raw) == digest, CODE)
            if leaf == "app_child":
                replacements = {
                    b"def coordinate(owner, native, evidence_dir):": b"def coordinate(owner, native, evidence_dir, r1_only):",
                    b'"workinants.cloud-app-source8-result.v1"': f'"{SCHEMA}"'.encode(),
                    b'    return runtime["coordinate"](plan, evidence_dir)': (
                        b'    runtime["coordinator_type"] = r1_only(runtime["coordinator_type"])\n'
                        b'    return runtime["coordinate"](plan, evidence_dir)'),
                }
                S.require(all(raw.count(key) == 1 for key in replacements), CODE)
                for before, after in replacements.items():
                    raw = raw.replace(before, after)
            module = ModuleType(f"_workinants_fingerprint_{leaf}")
            module.__file__ = str(root / name)
            if leaf != "app_child":
                prior[leaf] = sys.modules.get(leaf, identity)
                sys.modules[leaf] = module
            exec(compile(raw, module.__file__, "exec", dont_inherit=True), module.__dict__)
            modules[leaf] = module
    finally:
        for name, old in prior.items():
            if old is identity:
                del sys.modules[name]
            else:
                sys.modules[name] = old
    return modules["app_child"]


def restrict(factory, S):
    def make(context, base):
        class Coordinator(factory(context, base)):
            def execute(self):
                self.evidence.value["selected_controls"] = [{"id": "R1_FINGERPRINT_FIXTURE_ONLY", "status": "NOT_RUN"}]
                self.evidence.value["limits"] = {"posture": "D", "assertion_promotions": 0, "fixture_reproduction_only": True}
                self.evidence.save()
                cases = [case for case in self.packet["cases"] if case["name"] == NAME]
                S.require(len(cases) == 1 and cases[0]["sql"] == NAME + ".sql" and cases[0]["kind"] == "normal"
                          and cases[0]["grant"] == NAME and len(self.packet["grants"][NAME]["allowed_fields"]) == 208, CODE)
                self.setup()
                self.run_case(cases[0])
                S.require(self.source_committed is True and self.scheduled is False and len(self.instances) == 1
                          and len(self.evidence.value["results"]) == 1, CODE)
                self.native_parity("FINAL_FULL_NATIVE_PARITY")
                result = self.evidence.value["results"][0]
                result["historical_r1_claim"] = result.pop("claim")
                self.evidence.value.update(status=PASS, current_case=None, current_stage="COMPLETE")
                self.evidence.value["selected_controls"][0]["status"] = "FIXTURE_OBSERVED"
                self.evidence.save()

        return Coordinator

    return make


def run(module, owner, native, location, S):
    details = module.coordinate(owner, native, location, lambda factory: restrict(factory, S))
    return deepcopy(details)
