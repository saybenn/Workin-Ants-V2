"""Reproduce the scoped synthetic Track rehearsal inputs from approved fixtures."""

import argparse
import hashlib
import json
from pathlib import Path
from uuid import UUID


CUSTOMER = "scripts/sql-review/cloud-p0d-known-customer-v1/proof/fixture.json"
WORKER = "review-output/worker-recovery-control-rehearsal/fixtures.json"
CATALOG = "review-output/worker-recovery-control-rehearsal/independent-fixtures.sql"
APP = "review-output/app-write-two-guard-observation-v2/fixtures.json"
WORK = "scripts/sql-review/cloud-p0d-known-work-v1/child/worker-fixture.json"
INPUTS = {
    CUSTOMER: "1b73d5682f7aec460911d2c12ef42f54d9c6642fcccc6afcee2aef7df26a5d14",
    WORKER: "497275a81de4c06bef1033a461f8cc3ada6d6b42bc1899ae77a7a1f0ca7678f0",
    CATALOG: "184d9778d34022d34b7c564a7e3892bc26a918ac41a19bca9f659c191e2b42cb",
    APP: "9a0b874d96fb621e20adfa5dcca5b1cc472f025507b171af056b58c9ff23c962",
    WORK: "b8d19e25202fc0e71cf083fb9c66fe1059653be0b7d21cabc8ac8569b97f8c1b",
}
CASE_PHASES = {
    "primary": ("CUSTOMER", "SCHEDULE", "CLAIM", "ENROLL", "REPLAY"),
    "rollback": ("FAULT_CUSTOMER", "FAULT_SCHEDULE", "FAULT_CLAIM", "LATE_FAILURE", "RETRY"),
}
ROWS = {
    "command": "command", "effect": "effect", "inbox": "inbox", "subscription": "subscription",
    "selection": "selection", "grant": "grant", "history": "history", "enrollment": "enrollment",
    "subscriptionEvidence": "subscription-evidence", "selectionEvidence": "selection-evidence",
    "grantEvidence": "grant-evidence", "attempt": "attempt",
}


def require(condition, code):
    if not condition:
        raise ValueError(code)


def digest(content):
    return hashlib.sha256(content).hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def checked_bytes(root, relative):
    path = root / relative
    require(path.resolve(strict=True) == path, relative)
    data = path.read_bytes()
    require(digest(data) == INPUTS[relative], relative)
    return data


def project_catalog(sql):
    tables = ("app.track_plans", "app.track_entitlement_definitions", "app.track_plan_entitlements")
    lines = sql.decode().splitlines()
    paired = [
        *(f"ALTER TABLE {table} DISABLE TRIGGER owner_commit;" for table in tables),
        "SET CONSTRAINTS ALL IMMEDIATE;",
        *(f"ALTER TABLE {table} ENABLE TRIGGER owner_commit;" for table in reversed(tables)),
    ]
    require(all(lines.count(line) == 1 for line in paired), "catalog_owner_commit_pairs")
    inserts = []
    for table in tables:
        candidates = [line for line in lines if line.startswith(f"INSERT INTO {table} (")]
        require(len(candidates) == 1 and candidates[0].endswith("clock_timestamp());"), "catalog_insert")
        inserts.extend(candidates)
    projected = [*paired[:3], *inserts, *paired[3:]]
    require(projected == sorted(projected, key=lines.index), "catalog_source_order")
    return ("\n".join(["BEGIN;", *projected, "COMMIT;"]) + "\n").encode()


def field_hash(fields, expected):
    require(len(fields) == expected and fields == sorted(set(fields)), "exact_field_shape")
    return digest("\n".join(fields).encode())


def change_ids(fields, mapping):
    def one(field):
        parts = field.split("/")
        parts[1] = mapping.get(parts[1], parts[1])
        return "/".join(parts)
    return sorted(one(field) for field in fields)


def track_fields(prior, label, ids, source_ids, target):
    allowed_id = {ids["work"], source_ids["CustomerProfile"], source_ids["free"], ids["plan"], ids["definition"],
                  ids["benefit"], *(ids[key] for key in ROWS.values())}
    expected = []
    for capability in prior["grants"][f"{label}-process"]["allowed_fields"]:
        model, row_id, operation, value, *_ = capability.split("/")
        if row_id not in allowed_id:
            continue
        if model == "RuntimeWorkItem" and operation in ("command", "effect") and value != ids[operation]:
            continue
        if model == "RuntimeWorkItem" and operation == "UPDATE" and value not in ("@row", "effectReceiptId"):
            continue
        expected.append(capability)
    return change_ids(expected, {source_ids["CustomerProfile"]: target["customerProfileId"],
                                 source_ids["free"]: target["defaultFreeIntentId"]})


def grant(role, owner, action, purpose, target_kind, target_id, generation, fields, expected, principal):
    return {"role": role, "owner": owner, "action": action, "purpose": purpose,
            "target_kind": target_kind, "target_id": target_id, "generation": generation,
            "fields_sha256": field_hash(fields, expected), "principal": principal}


def build(root):
    customer = json.loads(checked_bytes(root, CUSTOMER))
    worker = json.loads(checked_bytes(root, WORKER))
    app = json.loads(checked_bytes(root, APP))
    work = json.loads(checked_bytes(root, WORK))
    catalog_seed = project_catalog(checked_bytes(root, CATALOG))

    ids = worker["roots"]["A"]["ids"]
    catalog = {
        "planId": ids["plan"], "planKey": "worker-control-synthetic-free", "planVersion": "worker-control-synthetic.v1",
        "planContentHash": "a49b9655d7a26d743969acf3013d48cfe86a97f7cc4696333706f5d26daa5944",
        "definitionId": ids["definition"], "definitionKey": "worker-control-synthetic-boolean",
        "membershipId": ids["benefit"], "value": True, "usagePeriod": None,
    }
    require(all(f"'{value}'".encode() in catalog_seed for value in catalog.values() if isinstance(value, str)),
            "catalog_runtime_bytes")

    service = work["grants"]["claim-0"]["servicePrincipal"]
    cases = {}
    grants = {}
    all_ids = set()
    for case, label in (("primary", "A"), ("rollback", "B")):
        inputs = customer["cases"][case]
        target = inputs["target"]
        worker_root = worker["roots"][label]
        ids = worker_root["ids"]
        rows = {field: ids[prior] for field, prior in ROWS.items()}
        require((ids["plan"], ids["definition"], ids["benefit"]) == (
            catalog["planId"], catalog["definitionId"], catalog["membershipId"]), "shared_finite_catalog")
        group_ids = [ids["work"], *rows.values(), *(value for key, value in target.items() if key != "decisionRef")]
        require(all(str(UUID(value)) == value for value in group_ids) and len(group_ids) == len(set(group_ids))
                and not all_ids.intersection(group_ids), "disjoint_synthetic_ids")
        all_ids.update(group_ids)
        require(field_hash(inputs["fields"], 179) == inputs["fieldsSha256"], "customer_fields")

        cases[case] = {"customer": inputs, "workId": ids["work"], "rows": rows,
                       "decisionRef": worker["service_principal"], "historyName": "synthetic-default-free-enrolled.v1",
                       "attemptReasonCode": "synthetic-worker-control-enrolled"}
        source_phase, schedule_phase, claim_phase, first_phase, second_phase = CASE_PHASES[case]
        schedule_template = app["grants"]["schedule"]
        claim_template = work["grants"]["claim-0"]
        schedule_fields = change_ids(schedule_template["allowed_fields"], {schedule_template["target_id"]: ids["work"]})
        require(schedule_fields == worker["grants"][f"{label}-schedule"]["allowed_fields"], "accepted_schedule_caps")
        claim_fields = change_ids(claim_template["allowedFields"], {claim_template["targetId"]: ids["work"]})
        claims_without_effect = [field for field in worker["grants"][f"{label}-claim"]["allowed_fields"]
                                 if not field.endswith("/UPDATE/effectReceiptId")]
        require(claim_fields == claims_without_effect, "accepted_claim_caps")

        grants[source_phase] = grant("wa_app_runtime", "customer_buyer_profile", "SH-004.v1", "provision", "CustomerProfile",
                                     target["customerProfileId"], 0, inputs["fields"], 179, target["userId"])
        grants[schedule_phase] = grant("wa_app_runtime", "platform_integration_owner", "runtime.schedule_work.v1", "work.schedule",
                                       "RuntimeWorkItem", ids["work"], 0, schedule_fields, 25, target["userId"])
        grants[claim_phase] = grant("wa_worker", "platform_integration_owner", "runtime.claim_work.v1", "work.claim",
                                    "RuntimeWorkItem", ids["work"], 0, claim_fields, 20, service)
        projection = track_fields(worker, label, ids, worker_root["source"]["ids"], target)
        for phase in (first_phase, second_phase):
            grants[phase] = grant("wa_worker", "track_subscription_entitlement", "assignDefaultFreeTrack.v1",
                                  "default_free_enrollment", "RuntimeWorkItem", ids["work"], 1, projection, 358, service)

    fixture = {"schema": "workinants.p0d-known-track-fixture.v1", "catalog": catalog, "servicePrincipal": service, "cases": cases}
    grants["STALE"] = grants["ENROLL"].copy()
    return {"track-fixture.json": encode(fixture), "catalog-seed.sql": catalog_seed, "expected-grants.json": encode(grants)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    root = args.source_root
    out = args.output
    require(root.resolve(strict=True) == root and out.resolve(strict=True) == out and out.is_dir() and out != root,
            "canonical_input_and_output_paths")
    for name, content in build(root).items():
        with (out / name).open("xb") as handle:
            handle.write(content)
        print(f"{digest(content)}  {name}")


if __name__ == "__main__":
    main()
