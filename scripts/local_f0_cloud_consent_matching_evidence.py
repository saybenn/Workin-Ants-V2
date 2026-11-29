"""Admit the independently verified synthetic Consent rollback prefix as PARTIAL."""

import json
from pathlib import Path
import re

from local_f0_cloud_consent_evidence import APP_SQL, APPEND, EvidenceFailure, _canonical, _fields, _read, _same, document, require, sha


# Bind these only after the corrected actual run and independent approval.
PIN = {'archive': 'consent-matching-prefix-eb725c6a', 'run_id': 'eb725c6a-87e7-4f4d-bf7f-3c309ac72cb2', 'source_commit': 'd93e1b79c4757fdd25bec174a9ebf493ddfb9e72', 'source_tree': '503c10ce69e34f3c2dd76c8bb851cd44d0795440', 'packet_sha256': 'fa781da033016b75723d2b933e44b850cc79c200c571a0f0ff4a3ef78c329f1b', 'closure_sha256': '6ca7f6edfaf65d42f53da25bb2ce2adebc0ad0a5e71e641b944b42263459bf05', 'acceptance_sha256': '2a358c7014fede976416239a3907ee0c8518b91ee0f42da1b1334dd824166e0e'}
DERIVED_SHA = '6ef8ae1a64b57107035eac902885a0a6baa468c1ac9fa390cba6d30d80d7be8d'
CASE = 'P0C-IMMUTABLE-01'
ASSERTION = 'vector.CONSENT-EMPTY.positive'
EXPECTED = '5a7c826bd4c9142297c9ee0c9545fa750462ede1e82ef167b140619824cde6ff'
KIND = 'DERIVED_REVIEWED_CLOUD_MATCHING_CONSENT_ROLLBACK_PREFIX_PARTIAL_ONLY'
RAW_PASS = 'PASS_MATCHING_NONEMPTY_CONSENT_INSERT_AND_ROLLBACK_ONLY'
OUTER_PASS = 'PASS_MACHINERY_SUBSET_ONLY'
CLOSURE = 'independent-closure.json'
ACCEPTANCE = 'acceptance.json'
OUTER = 'evidence/run-evidence.json'
CHILD = 'evidence/noop-consent-matching-prefix-results.json'
EXIT = 'operation-exit.json'
MATCH = 'matching-nonempty'
KEY = 'consent_matching_prefix'
SCOPE = 'One exact synthetic matching nonempty Consent insert, same-transaction read, and explicit rollback under the existing restricted App scopes.'
LIMIT = 'Partial credit for the matching prefix. Durable Consent, the full chain, global context authority, and legal applicability remain unqualified.'
ASSET = (f"context/reconciliation/cloud-phase0-evidence/2026-11-27/{PIN['archive']}" if PIN else None)
DERIVED = f'{ASSET}/qualified-evidence.json' if ASSET else None
ROOT_FILES = ('attempt.json', 'operation.json', 'source-review.json', 'literal-review.json',
              'created-container.json', 'created-volume.json', 'run-manifest.json', EXIT,
              'independent-fresh-metadata.json', 'independent-live-metadata.json', 'independent-closed-metadata.json')
IDENTITY_KEYS = ('run_id', 'source_commit', 'source_tree', 'packet_sha256')


def _identity():
    require(type(PIN) is dict, 'MATCHING_CONSENT_AWAITING_ACTUAL_INDEPENDENT_BINDING')
    require(re.fullmatch(r'consent-matching(?:-prefix)?-[0-9a-f]{8}', PIN['archive'])
            and PIN['archive'].endswith(PIN['run_id'][:8])
            and re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', PIN['run_id'])
            and all(re.fullmatch(r'[0-9a-f]{40}', PIN[key]) for key in ('source_commit', 'source_tree'))
            and all(re.fullmatch(r'[0-9a-f]{64}', PIN[key]) for key in ('packet_sha256', 'closure_sha256', 'acceptance_sha256')),
            'MATCHING_CONSENT_EXACT_INDEPENDENT_PINS')
    return {key: PIN[key] for key in IDENTITY_KEYS}


def _capture(root, identity):
    path = root / ASSET
    raw = _read(path / CLOSURE, PIN['closure_sha256'])
    closure = document(raw)
    pins = closure['file_sha256']
    require(type(pins) is dict and all(re.fullmatch(r'(?:evidence/)?[a-z0-9][a-z0-9-]*\.json', name)
            and re.fullmatch(r'[0-9a-f]{64}', pin) for name, pin in pins.items())
            and {name for name in pins if '/' not in name} == set(ROOT_FILES)
            and len(pins) == len(ROOT_FILES) + closure['verified_evidence_files'], 'MATCHING_CONSENT_CLOSED_RAW_GRAPH')
    metadata, reviews = closure['metadata_observations'], closure['review_receipts']
    _fields(pins, {'operation.json': identity['packet_sha256'], EXIT: closure['operator_exit_receipt_sha256'],
                   OUTER: closure['outer_evidence_sha256'], CHILD: closure['child_sha256'],
                   'source-review.json': reviews['source'], 'literal-review.json': reviews['literal'],
                   'independent-fresh-metadata.json': metadata['preflight_sha256'],
                   'independent-live-metadata.json': metadata['live_sha256'],
                   'independent-closed-metadata.json': metadata['post_exit_sha256']}, 'MATCHING_CONSENT_RAW_PRIMARY_PINS')
    blobs = {name: _read(path / name, pin) for name, pin in pins.items()}
    blobs.update({CLOSURE: raw, ACCEPTANCE: _read(path / ACCEPTANCE, PIN['acceptance_sha256'])})
    require(sum(map(len, blobs.values())) <= 24 * 1024 * 1024, 'MATCHING_CONSENT_BOUNDED_RAW_CAPTURE')
    return closure, blobs


def _proof(closure, blobs, identity):
    decision = 'EXACT_MATCHING_CONSENT_INSERT_ROLLBACK_AND_CLEANUP_VERIFIED'
    target = {key: closure[key] for key in ('container_id', 'volume_created_at')}
    reviewed = {**identity, **target, 'decision': decision, 'reviewer': closure['reviewer'],
                'status': RAW_PASS, 'operator_exit_code': 0, 'cleanup_verified': True}
    require(len({closure['operator'], closure['reviewer'], closure['source_author']}) == 3,
            'MATCHING_CONSENT_INDEPENDENT_REVIEWER')
    _fields(closure, {**reviewed, 'schema': 'workinants.cloud-f0-consent-matching-prefix-independent-closure.v1',
                      'operator': '/root', 'outer_status': OUTER_PASS, 'evidence_complete': True,
                      'case_id': CASE, 'related_assertion': ASSERTION, 'verified_generated_source8_members': 8},
            'MATCHING_CONSENT_ACTUAL_INDEPENDENT_CLOSURE')
    scope = closure['scope']
    _fields(scope, {'posture': 'D', 'step20_activated': False, 'assertion_promotions': 0,
                    'supported_assertion_ceiling': f'{CASE}/{ASSERTION}', 'eligible_mapped_status': 'PARTIAL_ONLY',
                    'assertion_expected_sha256': EXPECTED, 'consent_durable_acceptance_qualified': False,
                    'consent_chain_qualified': False, 'legal_applicability_qualified': False,
                    'agegate_qualified': False, 'p0e_qualified': False},
            'MATCHING_CONSENT_PARTIAL_CEILING')
    native = closure['exact_native_and_ledger']
    _fields(document(blobs[ACCEPTANCE]), {**reviewed, 'posture': 'D', 'step20_active': False,
          'assertion_promotions': 0, 'independent_closure_sha256': PIN['closure_sha256'], 'scope': scope,
          'outer_evidence_sha256': closure['outer_evidence_sha256'], 'exact_native_and_ledger': native,
          'file_sha256': {**closure['file_sha256'], CLOSURE: PIN['closure_sha256']}}, 'MATCHING_CONSENT_EXACT_ACCEPTANCE')

    plan, exit_record, outer, child = (document(blobs[name]) for name in ('operation.json', EXIT, OUTER, CHILD))
    _fields(plan, {'source': {'commit': identity['source_commit'], 'tree': identity['source_tree']},
                   'run_id': identity['run_id'], 'posture': 'D', 'assertion_promotions': 0, 'candidate_adoption': False},
            'MATCHING_CONSENT_EXACT_PLAN')
    proof = plan[KEY]['recipe']
    require(sha(_canonical(proof)) == plan[KEY]['recipe_sha256'] == closure['recipe_sha256'],
            'MATCHING_CONSENT_EXACT_RECIPE')
    _fields(proof, {'case_id': CASE, 'related_assertion': ASSERTION, 'runtime': 'NOT_RUN',
                    'grants_maximum': 3, 'fixture_run_id': closure['fixture_run_id'],
                    'source8_history_sha256': [APP_SQL, APPEND]}, 'MATCHING_CONSENT_EXACT_POSITIVE_SCOPE')
    _fields(exit_record, {**identity, 'observer': '/root', 'method': 'ACTUAL_OPERATING_PROCESS_EXIT', 'exit_code': 0,
                          'stdout_status': OUTER_PASS, 'evidence_complete': True,
                          'first_reported_failure': None, 'outer_evidence_sha256': sha(blobs[OUTER])},
            'MATCHING_CONSENT_DIRECT_EXIT')
    require(exit_record.get('consent_status', exit_record.get('child_status')) == RAW_PASS,
            'MATCHING_CONSENT_RETAINED_RUNTIME_RESULT')
    _fields(outer, {**target, 'run_id': identity['run_id'], 'approved_commit': identity['source_commit'],
                    'approved_tree': identity['source_tree'], 'approved_packet_sha256': identity['packet_sha256'],
                    'status': OUTER_PASS, 'unexpected': [], 'immutable_source_postcheck': 'PASS',
                    'cleanup': 'EXACT_CONTAINER_VOLUME_AND_PRIVATE_SECRET_ABSENT',
                    'cleanup_full_container_identity_absent': True}, 'MATCHING_CONSENT_OWNER_CLOSURE')
    require(outer['transport']['unknown_closure'] is False, 'MATCHING_CONSENT_TRANSPORT_CLOSED')
    _fields(outer[KEY], {'status': RAW_PASS, 'child_status': RAW_PASS, 'first_failure': None,
             'entered_after_same_live_full8_noop': True, 'assertion_promotions': 0,
             'child_receipt': {'path': CHILD.removeprefix('evidence/'), 'bytes': len(blobs[CHILD]), 'sha256': sha(blobs[CHILD])}},
            'MATCHING_CONSENT_EXACT_CHILD_REFERENCE')
    _fields(child, {**identity, **target, 'status': RAW_PASS, 'case': MATCH, 'case_id': CASE, 'related_assertion': ASSERTION,
                    'fixture_run_id': closure['fixture_run_id'], 'recipe_sha256': closure['recipe_sha256'],
                    'first_failure': None, 'evidence_complete': True, 'remote_outcome_unconfirmed': False,
                    'complete_final_client_closure': True, 'assertion_promotions': 0, 'posture': 'D'},
            'MATCHING_CONSENT_RETAINED_CHILD_SUCCESS')
    actual = child['result']
    _same(actual, {'case': MATCH, 'status': RAW_PASS, 'one_bound_proof_inserted': True,
                   'same_transaction_readback': True, 'explicit_rollback_acknowledged': True,
                   'app_and_issuer_closed': True, 'tables_unchanged': 42, 'original_triggers_verified': 100,
                   'issued_grants_exact': 3, 'exact_consent_residue_zero': True, 'native_catalog_unchanged': True},
          'MATCHING_CONSENT_ROLLED_BACK_PROOF_ONLY')
    _same(closure['matching_consent_prefix'], {**actual, 'typed_ordered_child_operations': 29,
          'full42_checkpoints': 3, 'issuer_retained_columns_verified': 21}, 'MATCHING_CONSENT_REVIEWED_RESULT')
    require(len(child['operations']) == 29, 'MATCHING_CONSENT_TYPED_OPERATIONS')
    wanted = {'insert-proof.sql': {'one_exact_proof': True, 'same_transaction': True},
              'read-proof.sql': {'one_exact_proof': True, 'same_transaction': True},
              'rollback.sql': {'explicit_rollback_acknowledged': True}}
    _same([op for op in child['operations'] if op['stage'] in wanted],
          [{'stage': stage, 'exact_acknowledged_observation': True, 'observed': fact} for stage, fact in wanted.items()],
          'MATCHING_CONSENT_EXACT_ACKNOWLEDGED_PREFIX_AND_ROLLBACK')
    table_names = proof['full42_tables']
    states = child['table_observations']
    require(len(set(table_names)) == len(table_names) == 42, 'MATCHING_CONSENT_FULL42_TABLE_INVENTORY')
    _same([row['table'] for row in states['after_seed']], table_names, 'MATCHING_CONSENT_FULL42_EXACT_ORDER')
    _same(states['after_cases'], {MATCH: {'rows': states['after_seed'], 'excluded_issuer_grant_count': 3}},
          'MATCHING_CONSENT_FULL42_ROLLBACK_PARITY')
    _fields(native, {'initial_and_append_checksums': [APP_SQL, APPEND], 'native_snapshot_count': 9,
                     'native_checks_replayed': 29089, 'expression_observations_revalidated': 416,
                     'ledger_checks_replayed': 22, 'real_migration_history_rows': 2, 'complete_native_snapshots_identical': True,
                     'full8_ledger_fingerprints_unchanged_through_consent': True},
            'MATCHING_CONSENT_EXACT_NATIVE_AND_LEDGER')
    _fields(closure['metadata_observations'], {'exact_after_exit_censuses': 2, 'database_commands': 0,
                                              'docker_mutating_commands': 0}, 'MATCHING_CONSENT_CLEANUP_SCOPE')
    return actual, native


def derive_bytes(root):
    try:
        identity = _identity()
        closure, blobs = _capture(Path(root).resolve(strict=True), identity)
        actual, native = _proof(closure, blobs, identity)
    except (KeyError, TypeError, IndexError, OSError, RecursionError):
        raise EvidenceFailure('MATCHING_CONSENT_CLOSED_EVIDENCE_SHAPE') from None
    record = {'schema': 'workinants.cloud-matching-consent-prefix-qualified-evidence.v1', **identity,
              'actual_result': KIND, 'raw_runtime_result': RAW_PASS, 'database_posture': 'D',
              'application_sql_sha256': APP_SQL, 'migration_history': [APP_SQL, APPEND],
              'input_files_sha256': {name: sha(raw) for name, raw in blobs.items()}, 'native_and_ledger': native,
              'evidence_limit': LIMIT, 'claims': [{'case_id': CASE, 'assertion_id': ASSERTION, 'status': 'PARTIAL',
                  'expected_assertion_sha256': EXPECTED, 'qualification_scope': SCOPE, 'qualification_limit': LIMIT,
                  'matching_consent_prefix': actual}]}
    return (json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + '\n').encode('utf8')


def is_reference(row):
    return (row.get('actual_result') == KIND or bool(PIN and (
        row.get('evidence_path') == DERIVED or row.get('run_id') == PIN['run_id']
        or DERIVED_SHA is not None and row.get('evidence_sha256') == DERIVED_SHA)))


def links():
    identity = _identity()
    require(type(DERIVED_SHA) is str and re.fullmatch(r'[0-9a-f]{64}', DERIVED_SHA), 'MATCHING_CONSENT_QUALIFIED_PIN_REQUIRED')
    shared = {**identity, 'evidence_path': DERIVED, 'evidence_sha256': DERIVED_SHA, 'qualification_scope': SCOPE}
    return {**shared, 'case_id': CASE, 'assertion_id': ASSERTION, 'status': 'PARTIAL',
            'expected_assertion_sha256': EXPECTED, 'application_sql_sha256': APP_SQL, 'json_pointer': '/claims/0',
            'qualification_limit': LIMIT}, {**shared, 'actual_result': KIND}


def propose_ledger_delta(previous, derived):
    row, execution = links()
    require(type(derived) is bytes and sha(derived) == DERIVED_SHA, 'MATCHING_CONSENT_EXACT_QUALIFIED_BYTES')
    ledger = document(previous)
    require(type(ledger) is dict and all(type(ledger.get(key)) is list and all(type(entry) is dict for entry in ledger[key])
                                        for key in ('assertions', 'executions')), 'MATCHING_CONSENT_PRIOR_LEDGER_SHAPE')
    require(not any(map(is_reference, ledger['assertions'] + ledger['executions']))
            and all((entry['case_id'], entry['assertion_id']) != (CASE, ASSERTION) for entry in ledger['assertions']),
            'MATCHING_CONSENT_NEW_SINGLE_ROW_ONLY')
    ledger['assertions'].append(row)
    ledger['executions'].append(execution)
    return ledger


class QualificationBatch:
    def __init__(self, root, ledger):
        self.root = Path(root).resolve(strict=True)
        self.row, execution = links()
        self.raw = _read(self.root / DERIVED, DERIVED_SHA)
        require(self.raw == derive_bytes(self.root), 'MATCHING_CONSENT_DERIVED_BYTES_CLOSED')
        _same([row for row in ledger['assertions'] if is_reference(row)], [self.row], 'MATCHING_CONSENT_ONE_ASSERTION')
        _same([row for row in ledger['executions'] if is_reference(row)], [execution], 'MATCHING_CONSENT_ONE_EXECUTION')
        self.claimed = False
        self.closed = False
        self.failure = None

    def validate_claim(self, execution, row):
        try:
            require(not self.claimed and not self.closed and self.failure is None, 'MATCHING_CONSENT_ONE_CLAIM_USE')
            _same(row, self.row, 'MATCHING_CONSENT_ONLY_PARTIAL_AND_EXACT_POINTER')
            _same(execution, document(self.raw), 'MATCHING_CONSENT_EXACT_EXECUTION_PROOF')
            self.claimed = True
        except EvidenceFailure as error:
            self.failure = self.failure or str(error)
            raise EvidenceFailure(self.failure) from None

    def verify_unchanged(self):
        require(self.claimed and not self.closed and self.failure is None, 'MATCHING_CONSENT_REQUIRED_FINAL_CLAIM')
        require(_read(self.root / DERIVED, DERIVED_SHA) == self.raw == derive_bytes(self.root),
                'MATCHING_CONSENT_FINAL_BYTES_CLOSED')
        self.closed = True
