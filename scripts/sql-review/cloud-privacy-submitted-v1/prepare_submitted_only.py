"""Build a held, parser-validated source draft for a single P0-C owner INSERT."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import uuid

import pglast
from pglast import ast


BASE = Path('prisma/local-f0-runtime-lease-history-v1/migrations')
INITIAL = BASE / '20261117000100_f0_local_initial/migration.sql'
APPEND = BASE / '20261120000100_f0_runtime_lease_branch_v1/migration.sql'
CASE_PLAN = Path('context/reconciliation/database-candidate-tests.json')
ASSERTIONS = Path('context/reconciliation/local-f0-assertions.json')
SEED = Path('review-output/app-write-two-guard-observation-v2/independent-user-fixtures.sql')
TABLE_STATE = SEED.with_name('complete-state-observe.sql')
CASE = 'P0C-TABLE-PrivacyRequest-ALLOW'
ASSERTION = 'positive.wa_app_runtime.insert'
OWNER = 'privacy_data_erasure'
ACTION = 'SH-049.v1'
PURPOSE = 'owner:orchestrateWorkflowSteps'
MODEL = 'PrivacyRequest'
EVIDENCE_SCHEMA = 'urn:workinants:database-review:owner-evidence:v1#/$defs/PrivacyRequest'
DECISION = 'synthetic-privacy-submitted-source-only-v1'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def uid(name, kind):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f'workinants/p0c/privacy-submitted/v1/{name}/{kind}'))


def physical_columns(source, schema, table, verb):
    prefix = f'CREATE POLICY "p_app_runtime_{verb.lower()}" ON "{schema}"."{table}" '
    lines = [line for line in source.splitlines() if line.startswith(prefix)]
    assert len(lines) == 1
    spec = lines[0].split('ARRAY[', 1)[1].split(']', 1)[0]
    fields = re.findall(r"'([A-Za-z][A-Za-z0-9]*)'", spec)
    assert spec == ','.join(f"'{field}'" for field in fields)
    return fields


def source_contract(root):
    source8 = {str(path): sha((root / path).read_bytes()) for path in (INITIAL, APPEND)}
    assert list(source8.values()) == [
        '5ae39abf991f9c189e367eb6ab6968b0ad50836bf4220ac27ef8c18306ac26ad',
        '49c3345c281d8ef62355d5392d02085d5fdfa71f7193e7e0bd4264562c33cfb7',
    ]
    source = (root / INITIAL).read_text()
    cases = json.loads((root / CASE_PLAN).read_bytes())['tests']
    planned = next(record for record in cases if record['id'] == CASE)
    admission = next(row for row in planned['setup']['operation_dispositions']
                     if row['role'] == 'wa_app_runtime' and row['verb'] == 'INSERT')
    assert (admission['source_owner'], admission['action'], admission['purpose'], admission['root_kind'],
            admission['source_admission'], admission['current_expected']) == (
        OWNER, ACTION, PURPOSE, MODEL, 'ATTAINABLE_WITH_SYNTHETIC_FIXTURE', 'ALLOW_ONLY_COMPLETE_PATH')
    assert planned['phase'] == 'P0-C' and admission['dependency_ids'] == []
    assert "context_allows('privacy_data_erasure','SH-049.v1','PrivacyRequest',g.target_id,'owner:orchestrateWorkflowSteps')" in source
    assert "RETURN operation_name=g.action AND subject_scope=g.target_kind||':'||g.target_id;" in source
    assert "IF model_name=g.target_kind AND row_key<>g.target_id THEN RETURN false; END IF;" in source
    assert "result_body IS NULL OR (" in source
    assert "operation NOT IN ('SH-004.v1','SH-114.v1','assignDefaultFreeTrack.v1') OR result_body IS NOT NULL" in source
    assert '(state<>\'committed\' OR (result_digest IS NOT NULL AND' in source
    assert "THEN RAISE EXCEPTION 'missing exact atomic owner proof for PrivacyRequest'; END IF;" in source
    assert "evidence_schema_id='urn:workinants:database-review:owner-evidence:v1#/$defs/'||aggregate_kind" in source
    assert "IF NEW.status IN ('completed','partially_completed') OR NEW.completed_at IS NOT NULL" in source
    case = next(row for row in json.loads((root / ASSERTIONS).read_bytes())['cases'] if row['id'] == CASE)
    assertion = next(row for row in case['assertions'] if row['id'] == ASSERTION)
    assert (assertion['role'], assertion['declared_operation'], assertion['expected_outcome'],
            assertion['mandatory_for_case'], assertion['dependency_ids']) == (
        'wa_app_runtime', 'INSERT_REGISTERED_OWNER_ACTION_WITH_ATOMIC_PROOF',
        'ALLOW_COMPLETE_REGISTERED_PATH', True, [])
    return source, source8, admission, assertion


def transaction_body(case, with_evidence):
    request, person = case['request'], case['subject']
    command, evidence = case['command'], case['evidence']
    fingerprint = case['fingerprint']
    fact = f"""WITH proof AS (
  SELECT jsonb_build_object(
    'schema','database-owner-evidence.v1', 'owner','{OWNER}', 'model','{MODEL}',
    'primaryKey',jsonb_build_object('id',p.id), 'prior',NULL,
    'committed',jsonb_build_object('id',p.id,'userId',p.user_id,'type',p.type,'status',p.status,
      'revision',p.revision::text,'privacyGeneration',p.privacy_generation::text,
      'instructionGeneration',p.instruction_generation::text), 'decisionRef','{DECISION}') AS body
  FROM app.privacy_requests p
  WHERE p.id='{request}'::uuid AND p.user_id='{person}'::uuid AND p.type='access' AND p.status='submitted'
    AND p.revision=0 AND p.privacy_generation=0 AND p.instruction_generation=0
    AND p.verified_at IS NULL AND p.due_at IS NULL AND p.completed_at IS NULL
    AND p.mutation_transaction_id=pg_current_xact_id()::text
)
"""
    digest = "encode(sha256(convert_to(proof.body::text,'UTF8')),'hex')"
    query = f"""INSERT INTO app.privacy_requests (id,user_id,type,status,updated_at)
VALUES ('{request}'::uuid,'{person}'::uuid,'access','submitted',clock_timestamp());
{fact}INSERT INTO platform.runtime_command_receipt
  (id,owner_module_id,operation,subject_scope,semantic_key,fingerprint,state,source_revision,
   result_schema_id,result_schema_version,result_digest,result_body)
SELECT '{command}'::uuid,'{OWNER}','{ACTION}','{MODEL}:{request}',
       '{case['semantic_key']}','{fingerprint}','committed',0,
       '{EVIDENCE_SCHEMA}','1',{digest},NULL
FROM proof;
"""
    if with_evidence:
        query += f"""{fact}INSERT INTO platform.owner_mutation_evidence
  (id,command_receipt_id,owner_module_id,aggregate_kind,aggregate_id,previous_revision,
   committed_revision,action,decision_ref,evidence_schema_id,evidence_schema_version,evidence_digest,evidence_body)
SELECT '{evidence}'::uuid,'{command}'::uuid,'{OWNER}','{MODEL}','{request}',NULL,
       0,'{ACTION}','{DECISION}','{EVIDENCE_SCHEMA}','1',{digest},proof.body
FROM proof;
"""
    return query + 'SET CONSTRAINTS ALL IMMEDIATE;\n'


def fixture(source, name, subject, with_evidence):
    ids = {kind: uid(name, kind) for kind in ('request', 'command', 'evidence')}
    caps = []
    for key, model, schema, table, sizes in (
        ('request', MODEL, 'app', 'privacy_requests', (14, 16)),
        ('command', 'RuntimeCommandReceipt', 'platform', 'runtime_command_receipt', (12, 14)),
        ('evidence', 'OwnerMutationEvidence', 'platform', 'owner_mutation_evidence', (13, 15)),
    ):
        for verb, size in zip(('INSERT', 'SELECT'), sizes, strict=True):
            fields = physical_columns(source, schema, table, verb)
            assert len(fields) == size
            caps.extend(f'{model}/{ids[key]}/{verb}/{field}' for field in fields)
    caps.append(f"{MODEL}/{ids['request']}/revision/0")
    key = f'synthetic-privacy-submitted-v1-{name}'
    fingerprint = sha(json.dumps([OWNER, ACTION, ids['request'], subject, 'access', 'submitted'],
                                 separators=(',', ':')).encode())
    row = {
        **ids, 'subject': subject, 'semantic_key': key, 'fingerprint': fingerprint,
        'grant': {'database_login_role': 'wa_app_runtime', 'owner_module_id': OWNER,
                  'action': ACTION, 'purpose': PURPOSE, 'target_kind': MODEL, 'target_id': ids['request'],
                  'principal_user_id': subject, 'service_principal': None,
                  'policy_version': DECISION, 'security_generation': 0, 'source_generation': 0,
                  'allowed_fields': sorted(caps)},
        'expected': {'committed': with_evidence, 'app_insert_counts': [1, 1, 1] if with_evidence else [1, 1],
                     'exact_rejection': None if with_evidence else 'missing exact atomic owner proof for PrivacyRequest',
                     'sqlstate': None if with_evidence else 'P0001'},
    }
    assert len(set(caps)) == len(caps) == 85
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert pglast.__version__ == 'v7.21'
    root = args.source_root.resolve(strict=True)
    output = args.output.resolve()
    assert output.is_relative_to(Path('/workspace/scratch')) and not output.is_relative_to(root)
    source, source8, admission, assertion = source_contract(root)
    seed = (root / SEED).read_text()
    subjects = ('8136b2ae-cea6-5c8d-a04e-9bd70784c943', '0c0ba942-ce1f-5fd4-aa1f-466be695de97')
    assert all(f"('{subject}',false,0,0," in seed for subject in subjects)
    output.mkdir(mode=0o700)
    cases = {}
    for name, subject, with_evidence in zip(('submitted', 'missing-proof'), subjects, (True, False), strict=True):
        case = fixture(source, name, subject, with_evidence)
        query = transaction_body(case, with_evidence)
        nodes = [row.stmt for row in pglast.parse_sql(query)]
        assert isinstance(nodes[-1], ast.ConstraintsSetStmt)
        relations = [(node.relation.schemaname, node.relation.relname) for node in nodes[:-1]
                     if isinstance(node, ast.InsertStmt)]
        expected = [('app', 'privacy_requests'), ('platform', 'runtime_command_receipt')]
        if with_evidence:
            expected.append(('platform', 'owner_mutation_evidence'))
        assert relations == expected and len(nodes) == len(expected) + 1
        name = f'{name}.sql'
        (output / name).write_text(query)
        case['sql_sha256'] = sha(query.encode())
        cases[name] = case
    packet = {
        'stage': 'P0-C', 'status': 'SOURCE_DRAFT_NOT_RUN', 'posture': 'D', 'case': CASE,
        'assertion': assertion, 'planned_scope': admission, 'immutable_migrations': source8,
        'additional_source_hashes': {str(path): sha((root / path).read_bytes())
                                     for path in (SEED, TABLE_STATE, CASE_PLAN, ASSERTIONS)},
        'cases': cases,
    }
    (output / 'draft-manifest.json').write_text(json.dumps(packet, indent=2, sort_keys=True) + '\n')
    print(f'{len(cases)} held parse-verified cases, source8 immutable, database execution NOT_RUN')


if __name__ == '__main__':
    main()
