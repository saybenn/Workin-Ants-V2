"""Assemble the held AgeGate rewrite denials using exact synthetic Age facts."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import uuid

ROOT = Path(__file__).resolve().parents[3]
CASES = {
    "attempt-result-rewrite": ("app.age_gate_attempts", "UPDATE"),
    "attempt-delete": ("app.age_gate_attempts", "DELETE"),
    "block-extension": ("app.age_gate_blocks", "UPDATE"),
    "block-delete": ("app.age_gate_blocks", "DELETE"),
}
FIXTURE_TABLES = (
    "app.users", "app.user_security_profiles", "app.age_gate_attempts", "app.age_gate_blocks",
)
MODELS = ("User", "UserSecurityProfile", "AgeGateAttempt", "AgeGateBlock")
APP = "wa_app_runtime"
CASE_ID = "P0C-IMMUTABLE-01"
ASSERTION = "vector.AGE-APPEND.adversarial"
ASSERTION_SHA = "ba9e777a5f813efec1fb5872f59e910afd34a001d7e7e4cf856ef155c27a7849"
ASSERTION_FULL_SHA = "657ec0e70d095fb22e550a7907f3ded44cfefa3553d81edd00bc5714cad77149"
STAGE = "AGEGATE_IMMUTABLE_DENIALS"
SCHEMA = "workinants.cloud-agegate-immutable-held.v1"
HISTORY = "prisma/local-f0-runtime-lease-history-v1/migrations"
INITIAL = f"{HISTORY}/20261117000100_f0_local_initial/migration.sql"
APPEND = f"{HISTORY}/20261120000100_f0_runtime_lease_branch_v1/migration.sql"
INITIAL_SHA = "5ae39abf991f9c189e367eb6ab6968b0ad50836bf4220ac27ef8c18306ac26ad"
APPEND_SHA = "49c3345c281d8ef62355d5392d02085d5fdfa71f7193e7e0bd4264562c33cfb7"
CATALOG_SHA = "cfb1c1cc9855e72978eadcd9e4902174e2e97a39383d480a71133c1fb07360c4"
PLAN = ("context/reconciliation/local-f0-source-followups/0ff-read1161-install6850-reviewed-V6-V8-20261120/"
        "Remaining-immutable-CAS-source-facts-PLAN.json")
SIX = "review-output/scoped-read-companion-rehearsal"
FIXTURE = f"{SIX}/existing-scoped-read-fixtures.sql"
FIXTURE_KEYS = f"{SIX}/fixtures.json"
SIX_ACCEPTED = "context/reconciliation/local-f0-six-read-5f189aa-c662f807-qualified-evidence.json"
SIX_RAW = ("context/reconciliation/local-f0-run-assets/5f189aa-six-c662f807/evidence/scoped-read-component/"
          "scoped-read-companion-results.json")
NATIVE_ACCEPTED = "context/reconciliation/local-f0-native-1110fa4-4c894dba-qualified-evidence.json"
NATIVE_PARSER = "scripts/sql-review/run-native-table-denials-v3.py"
NATIVE_COLLECTOR = "scripts/sql-review/collect_native_catalog.sql"
EXPECTED_CATALOG = "review-output/native-runtime-lease-history-v1/expected.json"
TRIGGERS = "review-output/customer-stale-predecessor-v1/all100-trigger-observe.sql"
FULL42 = "review-output/customer-stale-predecessor-v1/full42-state-observe.sql"
PINS = {
    INITIAL: INITIAL_SHA,
    APPEND: APPEND_SHA,
    PLAN: "1b6985236eba944177f6055aec5408199f1e2fb5c8ec73218f75a3cea4980d2d",
    FIXTURE: "380d082367bc74b234a5bf7b99f7e16d16c2563d6e7f3400567457ca6dc86705",
    FIXTURE_KEYS: "7f5bd6e713a1f0eaf330c2acf0267cd45aa2e8f47467e03d6f4c4c6dc754420c",
    SIX_ACCEPTED: "07b49506e56918515816949e628569f89ba12066d2b7ecc2ecf60977bf92fe7f",
    SIX_RAW: "0da12d353efc4ae71474cb2f9637ce0870ea0813e456637d22fc8861e45b7dde",
    NATIVE_ACCEPTED: "1586330d18837b060f8968f85747151c4239271ef1c3cb3caad276773ddb1538",
    NATIVE_PARSER: "6e74115cc7a77e626c4379c5a5744efdede1257d04b206fc339e62a23fd49cd3",
    NATIVE_COLLECTOR: "9313c892ae3e5ade97167aa1818ed4b371d04b835ac736be7c13c3206bc85b3f",
    EXPECTED_CATALOG: "4f0fabc35968074f5d00e14c69771343d4e3efe118c92824c503ada0b9bdbc09",
    TRIGGERS: "1d46c9826a023fc320cf2837689f7c37f4edcd9e07a9f6861e6ab9d0b3503f26",
    FULL42: "9734d1ac9ac7488aa6b680168ba2e1949df42e8631fac9345c51a93023fdb06d",
}

EXPECTED_ACL = {
    "login_exact": True,
    "read_committed": True,
    "transaction_read_write": True,
    "no_bound_context": True,
    "role_is_restricted": True,
    "relation_rls_forced": True,
    "schema_usage": True,
    "schema_create": False,
    "select_id": True,
    "select_change_column": True,
    "update_table": False,
    "update_any_column": False,
    "delete_table": False,
}
FIXTURE_FLAGS = {"user_exact", "security_profile_exact", "attempt_exact", "block_exact", "same_setup_xid"}
FINGERPRINTS = {"attempt_sha256", "block_sha256"}
GLOBAL_CLIENTS = (
    "SELECT count(*) FROM pg_catalog.pg_stat_activity "
    "WHERE backend_type='client backend' AND pid<>pg_catalog.pg_backend_pid();\n"
)


class Held(ValueError):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def need(check, code):
    if not check:
        raise Held(code)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def checked(root, pins):
    blobs = {}
    for name, digest in pins.items():
        path = root / name
        need(path.resolve(strict=True) == path, "AGEGATE_PIN_PATH")
        raw = path.read_bytes()
        need(sha(raw) == digest, "AGEGATE_PIN_DRIFT")
        blobs[name] = raw
    return blobs


def parser():
    import pglast
    from pglast import parser as native

    need(pglast.__version__ == "v7.21"
         and sha(Path(pglast.__file__).read_bytes()) == "e085f1a529eedc4e9ddeecbd406255ed8580f4cef00b13a33e7fd056d8374084"
         and sha(Path(native.__file__).read_bytes()) == "c2ab2648a942b314ffcd7ab38f25c052ca08adc323fa556b0ed68b727320e711",
         "AGEGATE_PINNED_PGLAST_REQUIRED")
    return pglast


def check_prerequisites(blobs):
    selected = [row for row in json.loads(blobs[PLAN])["source_eligibility_and_scope_ceilings"]
                if row["case_id"] == CASE_ID and row["assertion_id"] == ASSERTION]
    need(len(selected) == 1 and selected[0]["expected_assertion_sha256"] == ASSERTION_SHA
         and selected[0]["whole_assertion_sha256"] == ASSERTION_FULL_SHA
         and selected[0]["source_plan_eligibility"] == "CANDIDATE_NATIVE_ACL_DENIALS_WITH_EXPLICIT_SYNTHETIC_SETUP_BOUNDARY",
         "AGEGATE_ASSERTION_SOURCE")
    prior, raw = [json.loads(blobs[path]) for path in (SIX_ACCEPTED, SIX_RAW)]
    claims = [row for row in prior["claims"] if row["case_id"] in {
        "P0C-TABLE-AgeGateAttempt-ALLOW", "P0C-TABLE-AgeGateBlock-ALLOW",
    }]
    need(prior["run_id"] == raw["run_id"] == "c662f807-c784-41ef-b937-ff2cce9bfd37"
         and raw["status"] == "PASS_FINITE_SCOPED_READ_COMPANION_SQL_SUBSET_ONLY"
         and raw["database_posture"] == "D" and raw["fixture_owner_bypass_restored"] is True
         and raw["evidence_complete"] is True and len(claims) == 2
         and all(row["status"] == "PASS" and row["assertion_id"] == "positive.wa_app_runtime.select"
                 and row["component"]["sha256"] == PINS[SIX_RAW]
                 and row["component"]["path"] == SIX_RAW for row in claims),
         "AGEGATE_SIXREAD_FIXTURE_PROVENANCE")
    native = json.loads(blobs[NATIVE_ACCEPTED])
    related = [row for row in native["claims"] if row["case_id"] in {
        "P0C-TABLE-AgeGateAttempt-DENY", "P0C-TABLE-AgeGateBlock-DENY",
    }]
    need(len(related) == 24 and all(row["status"] == "PASS"
         and row["assertion_id"].split(".")[1] in {"anon", "authenticated", "service_role"} for row in related),
         "AGEGATE_PRIOR_NATIVE_CLAIMS_SCOPE")
    need(json.loads(blobs[EXPECTED_CATALOG])["expected_sha256"] == CATALOG_SHA,
         "AGEGATE_SOURCE8_CATALOG_PIN")


def fixture_seed(blobs):
    original = blobs[FIXTURE].decode().splitlines()
    fixture = json.loads(blobs[FIXTURE_KEYS])
    first = {model: fixture["ids"][model][0] for model in MODELS}
    need(len(set(first.values())) == 4 and all(str(uuid.UUID(value)) == value for value in first.values()),
         "AGEGATE_EXACT_FIXTURE_IDS")
    adds = []
    for table, model in zip(FIXTURE_TABLES, MODELS, strict=True):
        pair = [line for line in original if line.startswith(f"INSERT INTO {table} (")
                and f"VALUES ('{first[model]}'" in line]
        need(len(pair) == 1, "AGEGATE_SIXREAD_FIXTURE_INSERT")
        adds.append(pair[0])
    toggles_off = [f"ALTER TABLE {table} DISABLE TRIGGER owner_commit;" for table in FIXTURE_TABLES]
    toggles_on = [f"ALTER TABLE {table} ENABLE TRIGGER owner_commit;" for table in reversed(FIXTURE_TABLES)]
    statements = ["BEGIN;", *toggles_off, *adds, "SET CONSTRAINTS ALL IMMEDIATE;", *toggles_on, "COMMIT;"]
    need(all(original.count(line) == 1 for line in statements) and
         statements == sorted(statements, key=original.index), "AGEGATE_EXACT_FIXTURE_PROJECTION")
    return first, "\n".join(statements) + "\n"


def scope_sql(ids):
    user, security, attempt, block = (ids[model] for model in MODELS)
    return f"""WITH
    actor AS (SELECT * FROM app.users WHERE id='{user}'::uuid),
    security AS (SELECT * FROM app.user_security_profiles WHERE id='{security}'::uuid),
    attempt AS (SELECT * FROM app.age_gate_attempts WHERE id='{attempt}'::uuid),
    block AS (SELECT * FROM app.age_gate_blocks WHERE id='{block}'::uuid)
SELECT jsonb_build_object(
    'user_exact',EXISTS (SELECT 1 FROM actor WHERE revision=0 AND privacy_generation=0 AND is_public
      AND email IS NULL AND handle IS NULL),
    'security_profile_exact',EXISTS (SELECT 1 FROM security WHERE user_id='{user}'::uuid AND revision=0 AND security_generation=0),
    'attempt_exact',EXISTS (SELECT 1 FROM attempt WHERE user_id='{user}'::uuid AND result='allowed'
      AND ip_hash IS NULL AND device_hash IS NULL AND region IS NULL AND birth_year IS NULL
      AND age_band IS NULL AND blocked_until IS NULL),
    'block_exact',EXISTS (SELECT 1 FROM block WHERE reason='synthetic-owner-read' AND blocked_until>created_at
      AND ip_hash IS NULL AND device_hash IS NULL),
    'same_setup_xid',EXISTS (SELECT 1 FROM actor a CROSS JOIN security s CROSS JOIN attempt t CROSS JOIN block b
      WHERE a.mutation_transaction_id=s.mutation_transaction_id
        AND a.mutation_transaction_id=t.mutation_transaction_id AND a.mutation_transaction_id=b.mutation_transaction_id
        AND a.mutation_transaction_id ~ '^[1-9][0-9]{{0,19}}$'),
    'attempt_sha256',(SELECT encode(sha256(convert_to(to_jsonb(t)::text,'UTF8')),'hex') FROM attempt t),
    'block_sha256',(SELECT encode(sha256(convert_to(to_jsonb(b)::text,'UTF8')),'hex') FROM block b)
);
"""


def acl_sql(table, leaf):
    return f"""SELECT jsonb_build_object(
    'login_exact',session_user='wa_app_runtime' AND current_user=session_user,
    'read_committed',current_setting('transaction_isolation')='read committed',
    'transaction_read_write',current_setting('transaction_read_only')='off',
    'no_bound_context',NULLIF(current_setting('wa.context_hash',true),'') IS NULL,
    'role_is_restricted',EXISTS (SELECT 1 FROM pg_roles WHERE rolname=session_user AND rolcanlogin
        AND NOT rolsuper AND NOT rolbypassrls AND NOT rolcreaterole AND NOT rolcreatedb AND NOT rolreplication),
    'relation_rls_forced',EXISTS (SELECT 1 FROM pg_class WHERE oid='{table}'::regclass AND relrowsecurity AND relforcerowsecurity),
    'schema_usage',has_schema_privilege(session_user,'app','USAGE'),
    'schema_create',has_schema_privilege(session_user,'app','CREATE'),
    'select_id',has_column_privilege(session_user,'{table}','id','SELECT'),
    'select_change_column',has_column_privilege(session_user,'{table}','{leaf}','SELECT'),
    'update_table',has_table_privilege(session_user,'{table}','UPDATE'),
    'update_any_column',has_any_column_privilege(session_user,'{table}','UPDATE'),
    'delete_table',has_table_privilege(session_user,'{table}','DELETE')
);
"""


def markers(case):
    need(case in CASES, "AGEGATE_CASE_SCOPE")
    stem = "WA_AG_" + case.upper().replace("-", "_")
    return f"{stem}_BEFORE", f"{stem}_AFTER"


def deny_sql(case, table, verb, ids):
    attempt = table.endswith("attempts")
    target = ids["AgeGateAttempt" if attempt else "AgeGateBlock"]
    if verb == "UPDATE":
        assignment = "result='blocked_underage'::app.age_gate_result" if attempt else "blocked_until=blocked_until+interval '1 day'"
        command = f"UPDATE {table} SET {assignment}"
    else:
        command = f"DELETE FROM {table}"
    before, after = markers(case)
    return f"SELECT '{before}';\n{command} WHERE id='{target}'::uuid;\nSELECT '{after}';\nROLLBACK;\n"


def check_native_scope(blobs):
    source = blobs[INITIAL].decode()
    append = blobs[APPEND].decode()
    need(re.findall(r"CREATE OR REPLACE FUNCTION ([^(]+)\(", append) == ["platform_private.runtime_transition"],
         "AGEGATE_SOURCE8_APPEND_SCOPE")
    for table in FIXTURE_TABLES[2:]:
        rel = table.split(".")[1]
        acl = [line for line in source.splitlines()
               if line.startswith("GRANT ") and f'ON "app"."{rel}" TO wa_app_runtime;' in line]
        expected = [
            f'ALTER TABLE "app"."{rel}" FORCE ROW LEVEL SECURITY;',
            f'CREATE TRIGGER physical_guard BEFORE INSERT OR UPDATE OR DELETE ON "app"."{rel}"',
            f'CREATE CONSTRAINT TRIGGER owner_commit AFTER INSERT OR UPDATE ON "app"."{rel}"',
        ]
        need([line.split()[1] for line in acl] == ["INSERT", "SELECT"] and all(mark in source for mark in expected),
             "AGEGATE_SOURCE8_NATIVE_ACL")


def check_sql(assets):
    parse = parser().parse_sql

    def statements(leaf):
        return [row.stmt for row in parse(assets[leaf])]

    def types(rows):
        return tuple(type(row).__name__ for row in rows)

    seed = statements("fixture-seed.sql")
    need(types(seed) == ("TransactionStmt",) + ("AlterTableStmt",)*4 + ("InsertStmt",)*4
         + ("ConstraintsSetStmt",) + ("AlterTableStmt",)*4 + ("TransactionStmt",), "AGEGATE_SEED_AST")
    need([f"{row.relation.schemaname}.{row.relation.relname}" for row in seed[5:9]] == list(FIXTURE_TABLES)
         and seed[0].kind.name == "TRANS_STMT_BEGIN" and seed[-1].kind.name == "TRANS_STMT_COMMIT", "AGEGATE_SEED_TARGETS")
    for leaf in ("fixture-scope.sql", "full42-state.sql", "trigger-observer.sql"):
        need(types(statements(leaf)) == ("SelectStmt",), "AGEGATE_READ_ONLY_AST")
    for case, (table, verb) in CASES.items():
        rows = statements(f"{case}/deny.sql")
        need(types(rows) == ("SelectStmt", verb.title()+"Stmt", "SelectStmt", "TransactionStmt")
             and rows[-1].kind.name == "TRANS_STMT_ROLLBACK" and rows[1].returningList is None
             and f"{rows[1].relation.schemaname}.{rows[1].relation.relname}" == table
             and rows[1].whereClause is not None and types(statements(f"{case}/acl.sql")) == ("SelectStmt",),
             "AGEGATE_BOUNDED_DENIAL_AST")


def assemble(root=ROOT):
    blobs = checked(root, PINS)
    check_prerequisites(blobs)
    check_native_scope(blobs)
    ids, setup = fixture_seed(blobs)
    state = blobs[FULL42].decode()
    old = " ORDER BY table_name) FROM ("
    marker = "__EXCLUDED_GRANT_IDS__"
    need(state.count(old) == state.count(marker) == 1, "AGEGATE_FULL42_PINNED_SHAPE")
    state = state.replace(old, ' ORDER BY table_name COLLATE "C") FROM (').replace(marker, "ARRAY[]::uuid[]")
    tables = re.findall(r"SELECT '((?:app|platform|platform_private)\.[a-z_]+)' AS table_name", state)
    need(len(tables) == len(set(tables)) == 42, "AGEGATE_FULL42_TABLES")
    assets = {"fixture-seed.sql": setup, "fixture-scope.sql": scope_sql(ids), "full42-state.sql": state,
              "trigger-observer.sql": blobs[TRIGGERS].decode()}
    for case, (table, verb) in CASES.items():
        assets[f"{case}/deny.sql"] = deny_sql(case, table, verb, ids)
        assets[f"{case}/acl.sql"] = acl_sql(table, "result" if table.endswith("attempts") else "blocked_until")
    check_sql(assets)
    return {
        "schema": SCHEMA, "status": "NOT_RUN", "posture": "D", "assertion_promotions": 0,
        "case_id": CASE_ID, "assertion_id": ASSERTION, "assertion_expected_sha256": ASSERTION_SHA,
        "source8_history_sha256": [INITIAL_SHA, APPEND_SHA], "source_pins": PINS,
        "fixture_ids": ids, "setup_only_owner_commit_tables": list(FIXTURE_TABLES),
        "full42_tables": sorted(tables), "issuer_grants": 0, "cases": [
            {"name": name, "table": table, "verb": verb, "login": APP, "expected_sqlstate": "42501"}
            for name, (table, verb) in CASES.items()
        ],
        "source_asset_sha256": {leaf: sha(raw.encode()) for leaf, raw in sorted(assets.items())},
    }, assets


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source-root", type=Path, default=ROOT)
    args = cli.parse_args()
    recipe, _ = assemble(args.source_root)
    print(canonical(recipe).decode())


if __name__ == "__main__":
    main()
