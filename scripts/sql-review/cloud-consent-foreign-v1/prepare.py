"""Build the held ten-case Consent mismatch matrix without DB access."""

import argparse
from pathlib import Path
import re
import uuid

import foreign_protocol as protocol
import prior

ROOT = prior.ROOT
SCHEMA = "workinants.cloud-consent-foreign-held.v1"
PRIOR_ACCEPTANCE = "context/reconciliation/cloud-phase0-evidence/2026-11-27/consent-context-9e65fe19/acceptance.json"
PRIOR_CLOSURE = "context/reconciliation/cloud-phase0-evidence/2026-11-27/consent-context-9e65fe19/independent-closure.json"
PINS = {
    PRIOR_ACCEPTANCE: "7ca748f16b8292bc8a32d138b76bc17afdfb7a8840389648feb4404d41fb718f",
    PRIOR_CLOSURE: "f4128bea58784c8fb678849cf719bdf00245f3d85e44ce686cb08a37a40e2193",
}
OWNER = "consent_disclosure"
CONTEXT_KIND = "ConsentLog"
ACTION = "SH-007.v1"
COLUMNS = (
    "id", "user_id", "type", "version", "accepted_at", "acceptance_key", "fingerprint",
    "action_owner", "action", "context_owner", "context_kind", "context_id", "presentation_hash",
    "content_revision_id", "presentation_id",
)
REFERENCE = "guard_reference.json"


def verify_preconditions(root, basis, blobs):
    old = basis.prepare
    plan = basis.protocol.strict_json(blobs[old.CASE_PLAN])
    planned = [row for row in plan["exact_selected_assertions"]
               if row["case_id"] == protocol.CASE_ID and row["assertion_id"] == protocol.ASSERTION]
    protocol.need(len(planned) == 1 and planned[0]["expected_assertion_sha256"] == protocol.ASSERTION_SHA
                  and planned[0]["whole_assertion_sha256"] == protocol.ASSERTION_FULL_SHA
                  and planned[0]["actual_status"] == "NOT_RUN", "FOREIGN_ASSERTION_SOURCE")
    source = blobs[old.INITIAL].decode()
    matches = re.findall(r"CREATE FUNCTION platform_private\.consent_guard\(\).*?AS \$wa\$(.*?)\$wa\$;", source, re.S)
    protocol.need(len(matches) == 1 and protocol.sha(matches[0].encode()) == protocol.BODY, "FOREIGN_EXACT_GUARD")
    lines = matches[0].split("\n")
    protocol.need("accepting subject is not current principal" in lines[3]
                  and "SELECT * INTO STRICT p FROM app.consent_presentation" in lines[5]
                  and "SELECT * INTO STRICT c FROM app.consent_content_revision" in lines[6]
                  and "exact consent binding required" in lines[16], "FOREIGN_EXACT_GUARD")
    prior_acceptance = basis.protocol.strict_json(prior.read(root, PRIOR_ACCEPTANCE, PINS[PRIOR_ACCEPTANCE]))
    prior.read(root, PRIOR_CLOSURE, PINS[PRIOR_CLOSURE])
    accepted = prior_acceptance["consent_controls"]
    protocol.need(prior_acceptance["decision"] == "EXACT_FOUR_CONSENT_CONTEXT_DENIALS_AND_CLEANUP_VERIFIED"
                  and prior_acceptance["cleanup_verified"] is True
                  and prior_acceptance["case_id"] == protocol.CASE_ID
                  and prior_acceptance["assertion_id"] == "vector.CONSENT-EMPTY.adversarial"
                  and accepted["case_order"] == list(basis.protocol.CASES)
                  and accepted["completed_cases"] == 4 and accepted["closed_issuer_grants"] == 12
                  and accepted["all_after_rollback_table_fingerprints_equal_after_seed"] is True,
                  "FOREIGN_PRIOR_CLOSED_CONSENT")
    refs = basis.protocol.strict_json((Path(__file__).parent / REFERENCE).read_bytes())
    protocol.need(refs["source8_consent_guard_body_sha256"] == protocol.BODY and refs["tag"] == "REL_17_11"
                  and refs["select_into_strict_zero_row"] == {
        "sqlstate": "P0002", "message": "query returned no rows", "function": protocol.FUNCTION,
        "presentation_line": 6, "content_revision_line": 7, "statement": "SQL statement",
        "routine": "exec_stmt_execsql", "native_file": "pl_exec.c", "native_line": 4378, "print_strict_params": False,
    }, "FOREIGN_PG17_STRICT_SOURCE_REFERENCE")


def identity_seed(old, blobs, actors):
    primary = old.identity_seed(blobs, *actors[0]).splitlines()
    foreign = old.identity_seed(blobs, *actors[1]).splitlines()
    prefix = ("INSERT INTO app.users(", "INSERT INTO app.user_security_profiles(")
    indices = [index for index,line in enumerate(primary) if line.startswith(prefix)]
    protocol.need(len(indices) == 2 and indices[1] == indices[0] + 1 and len(primary) == len(foreign)
                  and all(a == b for i, (a,b) in enumerate(zip(primary,foreign,strict=True)) if i not in indices),
                  "FOREIGN_TWO_SYNTHETIC_IDENTITY_INSERTS")
    end = indices[-1] + 1
    return "\n".join(primary[:end] + [foreign[index] for index in indices] + primary[end:]) + "\n"


def identities_sql(actors):
    rows = ",".join(f"('{user}'::uuid,'{security}'::uuid)" for user, security in actors)
    return f"""WITH fixture(id,security_id) AS (VALUES {rows})
SELECT count(*)=2 AND count(DISTINCT u.mutation_transaction_id)=1
 AND coalesce(bool_and(u.mutation_transaction_id=s.mutation_transaction_id),false)
FROM fixture f JOIN app.users u ON u.id=f.id
JOIN app.user_security_profiles s ON s.id=f.security_id AND s.user_id=u.id
WHERE NOT u.is_public AND u.revision=0 AND u.privacy_generation=0 AND u.email IS NULL
 AND s.revision=0 AND s.security_generation=0;
"""


def make_case(old, blobs, name, run, actors):
    user, foreign = (actor[0] for actor in actors)
    q = old.quoted
    root = {model: str(uuid.uuid5(run, f"{name}/{model}")) for model, *_ in old.PREFIX}
    content_id, p_id, proof_id = (root[model] for model, *_ in old.PREFIX)
    label = f"cloud-consent-foreign.{run.hex}.{name}"
    key = q(label)
    render_sha = old.digest_sql(q(old.RENDERED))
    content_sha = old.digest_sql(q(old.CONTENT))
    delta = {
        "foreign-user": f"'{foreign}'::uuid",
        "foreign-content": f"'{uuid.uuid5(run, f'{name}/alternate-content')}'::uuid",
        "wrong-action-owner": q("identity_access"),
        "wrong-action": q("SH-008.v1"),
        "wrong-context-owner": q("customer_buyer_profile"),
        "wrong-context-kind": q("ConsentPresentation"),
        "wrong-context-id": q(label + ".foreign-context"),
        "wrong-rendered-hash": old.digest_sql(q("Synthetic nonmatching rendering for the hash control.")),
    }
    submitted = {
        "id": f"'{proof_id}'::uuid", "user_id": f"'{user}'::uuid", "type": "'terms'::app.consent_type",
        "version": key, "accepted_at": protocol.ACCEPTED_AT + "::timestamptz", "acceptance_key": key,
        "fingerprint": old.digest_sql(key), "action_owner": q(OWNER), "action": q(ACTION),
        "context_owner": q(OWNER), "context_kind": q(CONTEXT_KIND), "context_id": key,
        "presentation_hash": render_sha, "content_revision_id": f"'{content_id}'::uuid",
        "presentation_id": f"'{p_id}'::uuid",
    }
    factor, _line = protocol.CASES[name]
    if name in delta:
        submitted[factor] = delta[name]

    grants = old.grants(blobs, user, root)
    seed = old.case_sql("wrong-action", user, root, label)
    leaves = {"publisher.sql": seed["publisher.sql"], "presentation.sql": seed["presentation.sql"]}
    stages = ["publisher.sql", "presentation.sql", "preread.sql"]
    extra_id = None
    if name == "foreign-content":
        extra_id = str(uuid.uuid5(run, f"{name}/alternate-content"))
        alternate = {**root, "ConsentContentRevision": extra_id}
        extra_label = label + ".alternate-content"
        extra = old.case_sql("wrong-action", user, alternate, extra_label)
        leaves["alternate-publisher.sql"] = extra["publisher.sql"]
        stages.insert(1, "alternate-publisher.sql")
        grants.insert(1, old.grants(blobs, user, alternate)[0])

    removed = None
    if name in protocol.EDGES:
        target = p_id if factor == "presentation" else content_id
        removed = f"ConsentLog/{proof_id}/{factor}/{target}"
        scoped = grants[-1]["allowed_fields"]
        protocol.need(len(scoped) == 64 and scoped.count(removed) == 1, "FOREIGN_EXACT_RELATIONSHIP_TOKEN")
        grants[-1] = {**grants[-1], "allowed_fields": [value for value in scoped if value != removed]}
    for grant in grants:
        grant["policy_version"] = "cloud-consent-foreign-fixture.v1"

    restriction = (
        f"p.user_id='{user}'::uuid AND p.content_revision_id='{content_id}'::uuid "
        f"AND p.action_owner='{OWNER}' AND p.action='{ACTION}' AND p.context_owner='{OWNER}' "
        f"AND p.context_kind='{CONTEXT_KIND}' AND p.context_id={key} AND p.rendered_hash={render_sha} "
        "AND p.render_version='cloud-consent-context-adversarial.v1'"
    )
    c_restriction = (
        f"c.type='terms' AND c.version={key} AND c.content_hash={content_sha} AND c.review_state='test_only' "
        "AND c.legal_approval_ref IS NULL AND c.jurisdiction_scope='synthetic'"
    )
    leaves["anchor.sql"] = f"""SELECT jsonb_build_object('count',count(*),
 'full_binding_exact',coalesce(bool_and({restriction} AND {c_restriction}
    AND p.created_at>=c.effective_from AND p.created_at<c.effective_until
    AND platform_private.context_subject('{user}'::uuid)),false),
 'presented_at',min(to_char(p.created_at AT TIME ZONE 'UTC','YYYY-MM-DD"T"HH24:MI:SS.US"Z"')))
FROM app.consent_presentation p JOIN app.consent_content_revision c ON c.id=p.content_revision_id
WHERE p.id='{p_id}'::uuid AND c.id='{content_id}'::uuid;
"""
    compare = (
        ("user_id", "user_id"), ("content_revision_id", "content_revision_id"), ("action_owner", "action_owner"),
        ("action", "action"), ("context_owner", "context_owner"), ("context_kind", "context_kind"),
        ("context_id", "context_id"), ("rendered_hash", "presentation_hash"),
    )
    mismatch = " + ".join(f"(p.{field} IS DISTINCT FROM {submitted[mapped]})::int" for field,mapped in compare)
    leaves["preread.sql"] = f"""WITH
 p AS (SELECT * FROM app.consent_presentation WHERE id='{p_id}'::uuid),
 c AS (SELECT * FROM app.consent_content_revision WHERE id='{content_id}'::uuid)
SELECT jsonb_build_object(
 'presentation_count',(SELECT count(*) FROM p),'content_count',(SELECT count(*) FROM c),
 'visible_binding_exact',(SELECT coalesce(bool_and({restriction}),true) FROM p)
     AND (SELECT coalesce(bool_and({c_restriction}),true) FROM c),
 'current_subject_matches',platform_private.context_subject('{user}'::uuid),
 'submitted_subject_matches',platform_private.context_subject({submitted["user_id"]}),
 'payload_mismatch_count',coalesce((SELECT {mismatch} FROM p),0),
 'strict_params_off',current_setting('plpgsql.print_strict_params',true)='off'
);
"""
    before, after = (q(marker) for marker in protocol.markers(name))
    leaves["deny.sql"] = (
        f"SELECT {before};\nINSERT INTO app.consent_logs (" + ",".join(COLUMNS) + ")\nVALUES (" +
        ",\n  ".join(submitted[col] for col in COLUMNS) + f");\nSELECT {after};\nROLLBACK;\n"
    )
    foreign_residue = f" OR id='{extra_id}'::uuid OR version={q(label + '.alternate-content')}" if extra_id else ""
    leaves["zero-case-residue.sql"] = f"""SELECT NOT EXISTS (
 SELECT FROM app.consent_content_revision WHERE id='{content_id}'::uuid OR version={key}{foreign_residue})
 AND NOT EXISTS (SELECT FROM app.consent_presentation WHERE id='{p_id}'::uuid)
 AND NOT EXISTS (SELECT FROM app.consent_logs WHERE id='{proof_id}'::uuid OR acceptance_key={key});
"""
    return {"name": name, "factor": factor, "grants_in_order": grants, "grant_stages": stages,
            "removed_relationship_token": removed, "status": "NOT_RUN"}, leaves


def check_sql(assets, parser):
    def statements(text):
        return [entry.stmt for entry in parser(text)]
    table = {"publisher.sql": "consent_content_revision", "alternate-publisher.sql": "consent_content_revision",
             "presentation.sql": "consent_presentation"}
    for path, text in assets.items():
        case, _, leaf = path.partition("/")
        if leaf == "deny.sql":
            rows = statements(protocol.bind_time(text, "2026-11-29T00:00:00.000000Z"))
            protocol.need([type(s).__name__ for s in rows] == ["SelectStmt", "InsertStmt", "SelectStmt", "TransactionStmt"]
                          and rows[-1].kind.name == "TRANS_STMT_ROLLBACK" and rows[1].relation.schemaname == "app"
                          and rows[1].relation.relname == "consent_logs" and rows[1].onConflictClause is None
                          and [col.name for col in rows[1].cols] == list(COLUMNS)
                          and len(rows[1].selectStmt.valuesLists) == 1 and rows[1].selectStmt.fromClause is None,
                          "FOREIGN_LITERAL_ATTEMPT_REQUIRED")
        elif leaf in table:
            rows = statements(text)
            protocol.need(len(rows) == 1 and type(rows[0]).__name__ == "InsertStmt"
                          and rows[0].relation.schemaname == "app" and rows[0].relation.relname == table[leaf],
                          "FOREIGN_PREFIX_ASSET_SHAPE")
        elif path != "identity-seed.sql":
            rows = statements(text)
            protocol.need(len(rows) == 1 and type(rows[0]).__name__ == "SelectStmt", "FOREIGN_OBSERVER_ASSET_SHAPE")
    seed = statements(assets["identity-seed.sql"])
    protocol.need(tuple(type(row).__name__ for row in seed) ==
                  ("TransactionStmt", "AlterTableStmt", "AlterTableStmt") + ("InsertStmt",)*4 +
                  ("ConstraintsSetStmt", "AlterTableStmt", "AlterTableStmt", "ConstraintsSetStmt", "TransactionStmt"),
                  "FOREIGN_IDENTITY_ONLY_AST")


def assemble(fixture_run_id, root=ROOT, basis=None):
    basis = basis or prior.modules(root)
    old = basis.prepare
    protocol.need(basis.protocol.uuid4(fixture_run_id), "FOREIGN_FRESH_FIXTURE_UUID")
    blobs = old.source_inputs(root)
    verify_preconditions(root, basis, blobs)
    run = uuid.UUID(fixture_run_id)
    actors = [tuple(str(uuid.uuid5(run, role + kind)) for kind in ("-user","-security"))
              for role in ("primary","foreign")]
    accepted, old_assets = old.assemble(fixture_run_id, root=root)
    assets = {name: old_assets[name] for name in ("trigger-observer.sql", "full42-state.sql")}
    assets.update({"identity-seed.sql": identity_seed(old, blobs, actors), "identity-present.sql": identities_sql(actors)})
    cases = []
    for name in protocol.CASES:
        variant, scoped = make_case(old, blobs, name, run, actors)
        cases.append(variant)
        assets.update({f"{name}/{leaf}": sql for leaf,sql in scoped.items()})
    check_sql(assets, old.parser().parse_sql)
    protocol.need(sum(len(item["grants_in_order"]) for item in cases) == protocol.COUNTS[-1],
                  "FOREIGN_FINITE_GRANT_COUNT")
    return {
        "schema": SCHEMA, "fixture_run_id": fixture_run_id, "status": "NOT_RUN",
        "posture": "D", "assertion_promotions": 0, "case_id": protocol.CASE_ID, "assertion_id": protocol.ASSERTION,
        "assertion_expected_sha256": protocol.ASSERTION_SHA, "source_pins": {**old.PINS, **PINS, **prior.PINS},
        "source8_history_sha256": accepted["source8_history_sha256"],
        "expected_native_catalog_sha256": accepted["expected_native_catalog_sha256"],
        "grants_maximum": protocol.COUNTS[-1], "full42_tables": accepted["full42_tables"],
        "setup_only_trigger_exceptions": accepted["setup_only_trigger_exceptions"],
        "guard_reference_sha256": protocol.sha((Path(__file__).parent / REFERENCE).read_bytes()),
        "cases": cases, "source_asset_sha256": {leaf: protocol.sha(sql.encode()) for leaf,sql in sorted(assets.items())},
    }, assets


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--fixture-run-id", required=True)
    cli.add_argument("--source-root", type=Path, default=ROOT)
    opts = cli.parse_args()
    doc, _ = assemble(opts.fixture_run_id, root=opts.source_root)
    print(protocol.canonical(doc).decode())
