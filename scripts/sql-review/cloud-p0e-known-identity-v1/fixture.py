"""Reproduce the three accepted account-A fixture inserts and trigger pairs."""

import hashlib
import json

COMPANION = "review-output/scoped-read-companion-rehearsal"
OLD_SQL = f"{COMPANION}/existing-scoped-read-fixtures.sql"
OLD_FIXTURE = f"{COMPANION}/fixtures.json"
ORIGINS = {
    OLD_SQL: "380d082367bc74b234a5bf7b99f7e16d16c2563d6e7f3400567457ca6dc86705",
    OLD_FIXTURE: "7f5bd6e713a1f0eaf330c2acf0267cd45aa2e8f47467e03d6f4c4c6dc754420c",
}
VALIDATION = "context/reconciliation/local-f0-scoped-read-companion-source-validation.json"
PRIOR_BASIS = "context/reconciliation/local-f0-run-assets/5f189aa-six-c662f807"
QUALIFIED = "context/reconciliation/local-f0-six-read-5f189aa-c662f807-qualified-evidence.json"
RESULT = f"{PRIOR_BASIS}/evidence/scoped-read-component/scoped-read-companion-results.json"
CLEANUP = f"{PRIOR_BASIS}/independent-cleanup.json"
POSITIVE = f"{COMPANION}/authprovideraccount-positive-root.sql"
PRIOR_PINS = {
    VALIDATION: "6c4cb8155864984d12ae8985b66fea4402ca7329501d8b818975caa09e7db6dd",
    QUALIFIED: "07b49506e56918515816949e628569f89ba12066d2b7ecc2ecf60977bf92fe7f",
    RESULT: "0da12d353efc4ae71474cb2f9637ce0870ea0813e456637d22fc8861e45b7dde",
    CLEANUP: "f01e5406fa4be4f02539b35cecc5f608ee3f61bfd36452f4aa7fec20f7e37405",
    POSITIVE: "c05eb2e66103cc7cacd0bb3116cc2186ab9c07f985e412c53126d15b1cf97cd1",
}
ACCOUNT = "e8181c41-caad-5c3d-bacc-4b07ec218909"
USER = "8a9a4b27-ce71-52f9-aa47-c45f09f71952"
SECURITY = "24bb1d93-a33d-5de1-aee2-0a6844186ce0"
FIELDS_SHA = "5a777a31ee4f8a6f7ed35b53b1a23dd5dd0c647e169cefaf4f7e479e790cd8e1"
OWNER, ACTION, PURPOSE, KIND = "identity_access", "SH-001.v1", "owner:resolveAuthenticatedActor", "AuthProviderAccount"
TABLES = {"app.users": USER, "app.user_security_profiles": SECURITY, "app.auth_provider_accounts": ACCOUNT}
CODE = "P0E_IDENTITY_EXACT_FIXTURE_UNCONFIRMED"


def source_projection(source):
    lines = source.decode().splitlines()
    selected = ["BEGIN;"]
    for table in TABLES:
        line = f"ALTER TABLE {table} DISABLE TRIGGER owner_commit;"
        if lines.count(line) != 1:
            raise ValueError(CODE)
        selected.append(line)
    for table, identity in TABLES.items():
        choices = [line for line in lines if line.startswith(f"INSERT INTO {table} ") and f"VALUES ('{identity}'" in line]
        if len(choices) != 1:
            raise ValueError(CODE)
        selected.extend(choices)
    selected.append("SET CONSTRAINTS ALL IMMEDIATE;")
    for table in reversed(TABLES):
        line = f"ALTER TABLE {table} ENABLE TRIGGER owner_commit;"
        if lines.count(line) != 1:
            raise ValueError(CODE)
        selected.append(line)
    selected.append("COMMIT;")
    if len(selected) != 12 or not all(lines.count(line) == 1 for line in selected) or selected != sorted(selected, key=lines.index):
        raise ValueError(CODE)
    return ("\n".join(selected) + "\n").encode()


def prior(root, blobs, S):
    """Bind only the earlier fixture/read provenance, with fresh Cloud authority elsewhere."""
    for path, digest in {**ORIGINS, **PRIOR_PINS}.items():
        raw = S.pinned(root, path, digest)
        S.require(path not in blobs or raw == blobs[path], CODE)
        blobs[path] = raw
    fixture, validation, accepted, result, cleanup = (S.unique_json(blobs[path], historical=True)
                                                      for path in (OLD_FIXTURE, VALIDATION, QUALIFIED, RESULT, CLEANUP))
    claim = [item for item in accepted["claims"] if item["case_id"] == "P0C-TABLE-AuthProviderAccount-ALLOW"]
    wanted = result["results"][58]
    S.require(len(claim) == 1 and claim[0]["status"] == "PASS" and claim[0]["whole_case_promoted"] is False
              and claim[0]["assertion_id"] == "positive.wa_app_runtime.select" and claim[0]["positive_protocol"] == wanted["case"]
              and claim[0]["component"] == {"path": RESULT, "sha256": PRIOR_PINS[RESULT], "json_pointer": "/results/58"}
              and claim[0]["source_statement_sha256"] == PRIOR_PINS[POSITIVE]
              and wanted["actual_login"] == "wa_app_runtime" and wanted["counts"] == {"root": 1, "foreign": 0}
              and wanted["tables_observed"] == 42 and wanted["operation_closed_before_observers"] is True
              and result["status"] == "PASS_FINITE_SCOPED_READ_COMPANION_SQL_SUBSET_ONLY"
              and result["database_posture"] == "D" and result["fixture_owner_bypass_restored"] is True
              and result["reviewed_packet_sha256"] == ORIGINS[OLD_FIXTURE]
              and result["reviewed_content_sha256"] == fixture["source_only_packet_sha256"]
              and fixture["prepared_files_sha256"][OLD_SQL.rsplit("/", 1)[-1]] == ORIGINS[OLD_SQL]
              and fixture["prepared_files_sha256"][POSITIVE.rsplit("/", 1)[-1]] == PRIOR_PINS[POSITIVE]
              and accepted["run_id"] == result["run_id"] == cleanup["run_id"]
              and cleanup["status"] == "PASS_INDEPENDENT_PHYSICAL_CLEANUP" and cleanup["Posture"] == "D"
              and cleanup["private_directory_absent"] is True and cleanup["pinned_image_retained"] is True
              and validation["source_files_sha256"][OLD_SQL] == ORIGINS[OLD_SQL], CODE)
    return {"historical_run_id": result["run_id"], "source_commit": result["source_commit"], "source_tree": result["source_tree"],
            "qualified_evidence_sha256": PRIOR_PINS[QUALIFIED], "component_sha256": PRIOR_PINS[RESULT],
            "source_projection_sha256": ORIGINS[OLD_SQL], "provenance_status": "HISTORICAL_FIXTURE_READ_ONLY"}
