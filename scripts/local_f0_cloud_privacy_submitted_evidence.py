"""Bind one submitted PrivacyRequest assertion to its independently reviewed Cloud run."""

import json
from pathlib import Path
import re

from local_f0_cloud_consent_evidence import EvidenceFailure, _fields, _read, _same, document, require, sha


ASSET = 'context/reconciliation/cloud-phase0-evidence/2026-11-27/privacy-submitted-dafba375'
DERIVED = f'{ASSET}/qualified-evidence.json'
DERIVED_SHA = '7f816991ae154097c2f3db5e087a66a5011f22c573e56cb3c8c975441162a65f'
KIND = 'DERIVED_REVIEWED_CLOUD_PRIVACY_SUBMITTED_INSERT_ASSERTION_ONLY'
CASE = 'P0C-TABLE-PrivacyRequest-ALLOW'
ASSERTION = 'positive.wa_app_runtime.insert'
EXPECTED = '2236f315d3df2a396b663522bb48f170d88ee4acbe2513d4f4b691d848dad47c'
APP_SQL = '5ae39abf991f9c189e367eb6ab6968b0ad50836bf4220ac27ef8c18306ac26ad'
APPEND = '49c3345c281d8ef62355d5392d02085d5fdfa71f7193e7e0bd4264562c33cfb7'
IDENTITY = {
    'run_id': 'dafba375-4c8c-4167-9a2d-1f31e59cd6d6',
    'source_commit': '1496f8d8f594d8e271aa5eff3a452b63bb31f6f5',
    'source_tree': 'c949e723a689e623c06bdd5ccb3d3f8a8922a08f',
    'packet_sha256': '52269fa8b3ccaa5705d6c944124bbc5a9972ba48a40d1744aba0d30259a0fa8a',
}
RAW_PASS = 'PASS_EXACT_SUBMITTED_PRIVACY_INSERT_AND_MISSING_PROOF_ROLLBACK_ONLY'
OUTER_PASS = 'PASS_MACHINERY_SUBSET_ONLY'
DECISION = 'EXACT_SUBMITTED_PRIVACY_INSERT_MISSING_PROOF_CONTROL_AND_CLEANUP_VERIFIED'
CLAIM = {'case_id': CASE, 'assertion_id': ASSERTION, 'status': 'PASS'}
SCOPE = 'One restricted App SH-049 INSERT of a synthetic submitted access request with same-transaction owner proof on Cloud source8.'
LIMIT = ('The claim covers the physical submitted source8 INSERT and atomic proof with SQL NULL command result_body. '
         'The deferred missing-proof control rolled back its source and command rows and retained its separately committed issuer grant.')
CLOSURE = 'independent-closure.json'
CLOSURE_SHA = '3d76c3af579f42b6c91a4502f5f79e805318ff15319a55ea4f52a33fe9826551'
ACCEPTANCE = 'acceptance.json'
ACCEPTANCE_SHA = '0569df32c2fe8632819e486395b1514a1df259b2dbd0ab8b2e051bc4feea61ef'
OUTER = 'evidence/run-evidence.json'
OUTER_SHA = '8d427b15541e21c7e677af7f6f42d99fb3b6663968c8ad242d5b69091b4cb05d'
EXIT = 'operation-exit.json'
EXIT_SHA = 'a666b3d2590033aad82e0a2eea9dfa528ea27d278bf14473acb84bd67410f23b'
SEED_TABLES = frozenset({'app.users', 'app.user_security_profiles'})
BUSINESS_TABLES = frozenset({'app.privacy_requests', 'platform.runtime_command_receipt', 'platform.owner_mutation_evidence'})
GRANTS = 'platform.database_action_grant'
LIMITED = {'posture': 'D', 'assertion_promotions': 0, 'step20_active': False}
MAX_CAPTURE = 22 * 1024 * 1024


def _capture(folder):
    closure_bytes = _read(folder / CLOSURE, CLOSURE_SHA)
    closure = document(closure_bytes)
    pins = closure['file_sha256']
    require(type(pins) is dict and len(pins) == 44 and not {CLOSURE, ACCEPTANCE, 'qualified-evidence.json'}.intersection(pins)
            and all(re.fullmatch(r'(?:evidence/)?[a-z0-9][a-z0-9-]*\.json', name) and type(digest) is str
                    and re.fullmatch(r'[a-f0-9]{64}', digest) for name, digest in pins.items()),
            'PRIVACY_SUBMITTED_EXACT_RAW_GRAPH')
    metadata = closure['metadata_observations']
    reviews = closure['source_and_literal_reviews']
    _fields(pins, {'operation.json': IDENTITY['packet_sha256'], EXIT: EXIT_SHA, OUTER: OUTER_SHA,
                   'independent-fresh-metadata.json': metadata['fresh_sha256'],
                   'independent-live-metadata.json': metadata['live_sha256'],
                   'independent-closed-metadata.json': metadata['closed_sha256'],
                   'source-review.json': reviews['source'], 'literal-review.json': reviews['literal']},
            'PRIVACY_SUBMITTED_PRIMARY_RAW_HASHES')
    blobs = {name: _read(folder / name, digest) for name, digest in pins.items()}
    blobs[CLOSURE] = closure_bytes
    blobs[ACCEPTANCE] = _read(folder / ACCEPTANCE, ACCEPTANCE_SHA)
    require(sum(map(len, blobs.values())) <= MAX_CAPTURE, 'PRIVACY_SUBMITTED_RAW_CAPTURE_SIZE')
    return closure, blobs


def _table_deltas(snapshots, tables):
    checkpoints = ('unborn', 'seeded', 'committed', 'rollback')
    require(set(snapshots) == set(checkpoints) and len(tables) == len(set(tables)) == 42
            and all(set(snapshots[name]) == set(tables) for name in checkpoints), 'PRIVACY_SUBMITTED_ALL_42_TABLES')
    empty = {'count': 0, 'rows_sha256': sha(b'[]')}
    _same(snapshots['unborn'], dict.fromkeys(tables, empty), 'PRIVACY_SUBMITTED_EMPTY_PRESTATE')
    stages = (dict.fromkeys(SEED_TABLES, 2), dict.fromkeys(BUSINESS_TABLES | {GRANTS}, 1), {GRANTS: 1})
    for before, after, delta in zip(checkpoints[:-1], checkpoints[1:], stages, strict=True):
        for table in tables:
            old, new = snapshots[before][table], snapshots[after][table]
            count = delta.get(table, 0)
            require(set(new) == set(empty) and type(new['count']) is int and new['count'] == old['count'] + count
                    and re.fullmatch(r'[a-f0-9]{64}', new['rows_sha256'])
                    and (new['rows_sha256'] != old['rows_sha256']) == (count > 0),
                    'PRIVACY_SUBMITTED_EXACT_STAGE_TABLE_DELTAS')


def _proof(closure, blobs):
    identity = {**IDENTITY, 'case_id': CASE, 'assertion_id': ASSERTION, 'status': RAW_PASS,
                'cleanup_verified': True, 'operator_exit_code': 0, 'decision': DECISION,
                'reviewer': '/root/age_review', 'outer_evidence_sha256': OUTER_SHA}
    _fields(closure, {**identity, 'operator': '/root', 'evidence_complete': True, 'outer_status': OUTER_PASS,
                       'operator_exit_receipt_sha256': EXIT_SHA, 'verified_evidence_files': 33},
            'PRIVACY_SUBMITTED_INDEPENDENT_ACTUAL_RUN')
    limits = {**LIMITED, 'p0f_qualified': False, 'supported_assertion_ceiling': f'{CASE}/{ASSERTION}'}
    _fields(closure['scope'], limits, 'PRIVACY_SUBMITTED_EXACT_SCOPE')
    received = document(blobs[ACCEPTANCE])
    _fields(received, {**identity, **LIMITED, 'schema': 'workinants.cloud-f0-privacy-submitted-acceptance.v1',
                       'independent_closure_sha256': CLOSURE_SHA, 'scope': closure['scope'],
                       'container_id': closure['created_container']['id'], 'volume_created_at': closure['created_volume']['created_at'],
                       'file_sha256': {**closure['file_sha256'], CLOSURE: CLOSURE_SHA},
                       'privacy_submitted': closure['privacy_submitted'], 'exact_native_and_ledger': closure['exact_native_and_ledger']},
            'PRIVACY_SUBMITTED_EXACT_ACCEPTANCE')
    _fields(document(blobs[EXIT]), {**IDENTITY, 'method': 'ACTUAL_OPERATING_PROCESS_EXIT', 'observer': '/root',
                                   'exit_code': 0, 'evidence_complete': True, 'stdout_status': OUTER_PASS,
                                   'privacy_status': RAW_PASS, 'cleanup_verified': True, 'outer_evidence_sha256': OUTER_SHA},
            'PRIVACY_SUBMITTED_DIRECT_EXIT')
    packet = document(blobs['operation.json'])
    _fields(packet, {'run_id': IDENTITY['run_id'], 'source': {'commit': IDENTITY['source_commit'], 'tree': IDENTITY['source_tree']},
                     'p0f_qualified': False, **LIMITED}, 'PRIVACY_SUBMITTED_ORIGINAL_PACKET')
    proof = packet['privacy_submitted']
    _fields(proof['assertion'], {'id': ASSERTION, 'role': 'wa_app_runtime', 'mandatory_for_case': True,
                                 'declared_operation': 'INSERT_REGISTERED_OWNER_ACTION_WITH_ATOMIC_PROOF',
                                 'expected_outcome': 'ALLOW_COMPLETE_REGISTERED_PATH', 'dependency_ids': []},
            'PRIVACY_SUBMITTED_REGISTERED_ASSERTION')
    require(proof['case'] == CASE and sha(proof['assertion']['expected_assertion'].encode()) == EXPECTED,
            'PRIVACY_SUBMITTED_ASSERTION_TEXT')
    _fields(proof['planned_scope'], {'action': 'SH-049.v1', 'purpose': 'owner:orchestrateWorkflowSteps',
                                    'role': 'wa_app_runtime', 'source_owner': 'privacy_data_erasure',
                                    'root_kind': 'PrivacyRequest', 'verb': 'INSERT'},
            'PRIVACY_SUBMITTED_REGISTERED_PHYSICAL_PATH')
    outer = document(blobs[OUTER])
    _fields(outer, {'approved_commit': IDENTITY['source_commit'], 'approved_tree': IDENTITY['source_tree'],
                    'approved_packet_sha256': IDENTITY['packet_sha256'], 'run_id': IDENTITY['run_id'], 'status': OUTER_PASS,
                    'container_id': received['container_id'], 'volume_created_at': received['volume_created_at'],
                    'cleanup': 'EXACT_CONTAINER_VOLUME_AND_PRIVATE_SECRET_ABSENT', 'cleanup_full_container_identity_absent': True,
                    'immutable_source_postcheck': 'PASS', 'final_original_references_verified': True, 'unexpected': []},
            'PRIVACY_SUBMITTED_FINAL_RAW_EVIDENCE')
    actual = outer['privacy_submitted']
    _fields(actual, {'status': RAW_PASS, 'client_closure': True, 'assertion_promotions': 0,
                     'cid': received['container_id'], 'volume_created_at': received['volume_created_at']},
            'PRIVACY_SUBMITTED_CHILD_CLOSED')
    _table_deltas(actual['table_observations'], proof['tables'])
    accepted = closure['privacy_submitted']
    _fields(accepted, {'actual_closed_protocol_events': 17, 'full42_checkpoints': 4, 'seed_user_security_rows': 4,
                      'successful_submitted_rows': 1, 'successful_same_xid_command_and_owner_evidence_rows': 2,
                      'separate_issuer_grants_exact': 2, 'issuer_grant_columns_compared': 21,
                      'negative_business_rows_rolled_back': 2, 'other_tables_unchanged_during_control': 41,
                      'native_sqlstate': 'P0001', 'deferred_guard': 'platform_private.commit_privacyrequest()',
                      'deferred_guard_body_line': 17, 'committed_submitted': actual['accepted_submitted'],
                      'deferred_missing_proof_control': actual['missing_proof']},
            'PRIVACY_SUBMITTED_ATOMIC_AND_ROLLBACK_SUMMARY')
    success, failed = actual['accepted_submitted'], actual['missing_proof']
    _fields(success, {'app_exit': 0, 'scope': {'xid': success['xid'], 'request_count': 1, 'command_count': 1,
                    'evidence_count': 1, 'source_exact': True, 'command_exact': True, 'evidence_exact': True}},
            'PRIVACY_SUBMITTED_SAME_XID_SOURCE_AND_PROOF')
    _fields(failed, {'app_exit': 3, 'sqlstate': 'P0001', 'body_line': proof['guard_line'], 'body_sha256': proof['guard_sha256'],
                     'scope_after': {'xid': None, 'request_count': 0, 'command_count': 0, 'evidence_count': 0,
                                     'source_exact': False, 'command_exact': False, 'evidence_exact': False}},
            'PRIVACY_SUBMITTED_DEFERRED_MISSING_PROOF')
    require(success['xid'] != failed['xid'] and success['grant_id'] != failed['grant_id'] and len(actual['operations']) == 17,
            'PRIVACY_SUBMITTED_DISTINCT_TRANSACTIONS_AND_GRANTS')
    native = closure['exact_native_and_ledger']
    _fields(native, {'native_snapshot_count': 10, 'complete_native_snapshots_identical': True,
                     'native_checks_replayed': 29089, 'expression_observations_revalidated': 416, 'ledger_checks_replayed': 22,
                     'real_migration_history_rows': 2, 'full8_ledger_fingerprints_unchanged': True,
                     'native_catalog_sha256': actual['native_sha256'], 'source8_migration_checksums': [APP_SQL, APPEND]},
            'PRIVACY_SUBMITTED_REVIEWED_NATIVE_AND_MIGRATION_LEDGER')
    return accepted, native


def derive_bytes(root):
    """Reproduce only the canonical one-assertion record."""
    try:
        closure, blobs = _capture(Path(root).resolve(strict=True) / ASSET)
        actual, native = _proof(closure, blobs)
    except (KeyError, TypeError, IndexError, OSError, RecursionError):
        raise EvidenceFailure('PRIVACY_SUBMITTED_CLOSED_EVIDENCE_SHAPE') from None
    record = {
        'schema': 'workinants.cloud-privacy-submitted-qualified-evidence.v1', **IDENTITY,
        'actual_result': KIND, 'raw_runtime_result': RAW_PASS, 'database_posture': 'D',
        'application_sql_sha256': APP_SQL, 'migration_history': [APP_SQL, APPEND],
        'input_files_sha256': {name: sha(raw) for name, raw in blobs.items()}, 'native_and_ledger': native,
        'evidence_limit': LIMIT, 'claims': [{**CLAIM, 'expected_assertion_sha256': EXPECTED,
            'qualification_scope': SCOPE, 'qualification_limit': LIMIT, **actual}],
    }
    return (json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + '\n').encode('utf8')


def is_reference(row):
    return (row.get('evidence_path') == DERIVED or row.get('run_id') == IDENTITY['run_id']
            or row.get('evidence_sha256') == DERIVED_SHA or row.get('actual_result') == KIND)


def links():
    evidence = {**IDENTITY, 'evidence_path': DERIVED, 'evidence_sha256': DERIVED_SHA, 'qualification_scope': SCOPE}
    row = {**evidence, **CLAIM, 'expected_assertion_sha256': EXPECTED, 'application_sql_sha256': APP_SQL,
           'json_pointer': '/claims/0', 'qualification_limit': LIMIT}
    return row, {**evidence, 'actual_result': KIND}


def propose_ledger_delta(previous, derived):
    require(type(derived) is bytes and sha(derived) == DERIVED_SHA, 'PRIVACY_SUBMITTED_EXACT_QUALIFIED_BYTES')
    ledger = document(previous)
    require(type(ledger) is dict and all(type(ledger.get(key)) is list and all(type(row) is dict for row in ledger[key])
                                       for key in ('assertions', 'executions')), 'PRIVACY_SUBMITTED_PRIOR_LEDGER_SHAPE')
    require(not any(map(is_reference, ledger['assertions'] + ledger['executions']))
            and all((row['case_id'], row['assertion_id']) != (CASE, ASSERTION) for row in ledger['assertions']),
            'PRIVACY_SUBMITTED_NEW_ASSERTION_AND_EXECUTION_ONLY')
    row, execution = links()
    ledger['assertions'].append(row)
    ledger['executions'].append(execution)
    return ledger


class QualificationBatch:
    def __init__(self, root, ledger):
        self.root = Path(root).resolve(strict=True)
        self.raw = _read(self.root / DERIVED, DERIVED_SHA)
        require(self.raw == derive_bytes(self.root), 'PRIVACY_SUBMITTED_DERIVED_BYTES_CLOSED')
        self.row, execution = links()
        _same([row for row in ledger['assertions'] if is_reference(row)], [self.row], 'PRIVACY_SUBMITTED_ONE_MAPPED_ASSERTION')
        _same([row for row in ledger['executions'] if is_reference(row)], [execution], 'PRIVACY_SUBMITTED_ONE_MAPPED_EXECUTION')
        self.claimed = False
        self.closed = False
        self.failure = None

    def _reject(self, error):
        self.failure = self.failure or str(error)
        raise EvidenceFailure(self.failure) from None

    def validate_claim(self, execution, row):
        try:
            require(self.failure is None and not self.claimed and not self.closed, 'PRIVACY_SUBMITTED_ONE_CLAIM_USE')
            _same(row, self.row, 'PRIVACY_SUBMITTED_ASSERTION_AND_POINTER')
            _same(execution, document(self.raw), 'PRIVACY_SUBMITTED_EXACT_EXECUTION_PROOF')
            self.claimed = True
        except EvidenceFailure as error:
            self._reject(error)

    def verify_unchanged(self):
        try:
            require(self.failure is None and self.claimed and not self.closed, 'PRIVACY_SUBMITTED_FINAL_CLAIM_REQUIRED')
            require(_read(self.root / DERIVED, DERIVED_SHA) == self.raw == derive_bytes(self.root),
                    'PRIVACY_SUBMITTED_ALL_BYTES_CLOSED')
            self.closed = True
        except EvidenceFailure as error:
            self._reject(error)
