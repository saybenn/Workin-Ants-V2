"""Admit the single independently verified foreign Consent assertion."""

import json
from pathlib import Path
import re

from local_f0_cloud_consent_evidence import EvidenceFailure, _canonical, _fields, _read, _same, document, require, sha


ASSET = 'context/reconciliation/cloud-phase0-evidence/2026-11-27/consent-foreign-38286538'
DERIVED = f'{ASSET}/qualified-evidence.json'
DERIVED_SHA = 'fa258a201c9c7654710ebb1645a16003ddb40dd8dd48e4ea1a4d26acf5e2e84e'
KIND = 'DERIVED_REVIEWED_CLOUD_FOREIGN_CONSENT_ASSERTION_ONLY'
CASE = 'P0C-IMMUTABLE-01'
ASSERTION = 'control.foreign_consent'
EXPECTED = '99b65465f843b9078ffe015e99189aeeca82d82cf0db79cd261489cd90b64518'
APP_SQL = '5ae39abf991f9c189e367eb6ab6968b0ad50836bf4220ac27ef8c18306ac26ad'
APPEND = '49c3345c281d8ef62355d5392d02085d5fdfa71f7193e7e0bd4264562c33cfb7'
BODY = '61dc444ce22f462fbbfcfa706f0cfdce5a7e16a028592b51d1fec07fa219e7ae'
IDENTITY = {
    'run_id': '38286538-a5c3-4011-a277-53c3cee968e9',
    'source_commit': '2b797e3bb0b5d642709f0a335d3d22cbe917544b',
    'source_tree': '7253f5f3e1feb23de651845b4681f1b9a06aceab',
    'packet_sha256': 'ec78c06216af2547be25af382d931f9dc7c67c72cbf53dff296c17ff3bca4177',
}
TARGET = {'container_id': 'e662b2846fb1210fe6b677a3e3883a4c4bf05b527b352e62aaad04d1d280162a',
          'volume_created_at': '2026-11-29T03:35:50Z'}
FIXTURE = '2a192d9e-0dbf-4ea0-af90-5aaf776c5c1d'
CASES = (
    ('foreign-user', 'user_id', '42501', 4),
    ('foreign-content', 'content_revision_id', 'P0001', 17),
    ('wrong-action-owner', 'action_owner', 'P0001', 17),
    ('wrong-action', 'action', 'P0001', 17),
    ('wrong-context-owner', 'context_owner', 'P0001', 17),
    ('wrong-context-kind', 'context_kind', 'P0001', 17),
    ('wrong-context-id', 'context_id', 'P0001', 17),
    ('wrong-rendered-hash', 'presentation_hash', 'P0001', 17),
    ('missing-presentation-edge', 'presentation', 'P0002', 6),
    ('missing-content-edge', 'contentRevision', 'P0002', 7),
)
ORDER = [name for name, *_ in CASES]
RETENTION = [3, 7, 10, 13, 16, 19, 22, 25, 28, 31]
RAW_PASS = 'PASS_TEN_FOREIGN_CONSENT_SCOPE_DENIALS_ONLY'
OUTER_PASS = 'PASS_MACHINERY_SUBSET_ONLY'
DECISION = 'EXACT_TEN_FOREIGN_CONSENT_SCOPE_DENIALS_AND_CLEANUP_VERIFIED'
CLOSURE = 'independent-closure.json'
CLOSURE_SHA = 'd4f402a113516e6d22c919a63f2a263ca84e475dec6db8a55acbd7402f4d7a94'
ACCEPTANCE = 'acceptance.json'
ACCEPTANCE_SHA = '45eb5188590d3f98c575501407077d64715b0f60c97af674795ec5fa48a614fc'
CHILD = 'evidence/noop-consent-foreign-results.json'
OUTER = 'evidence/run-evidence.json'
EXIT = 'operation-exit.json'
SCOPE = ('Ten synthetic restricted App Consent binding denials on Cloud PostgreSQL 17.11 source8, '
         'including two strict guard failures after a single missing relationship capability.')
LIMIT = ('Each denied App transaction rolled back. The 42-table comparisons exclude the 31 separately committed issuer '
         'grants whose 21 fields were checked independently of the App transactions. The result covers the foreign Consent '
         'denial control. Positive Consent paths, legal applicability, AgeGate, hosting, and release require separate evidence.')


def _capture(root):
    folder = root / ASSET
    closure_bytes = _read(folder / CLOSURE, CLOSURE_SHA)
    closure = document(closure_bytes)
    pins = closure['file_sha256']
    require(type(pins) is dict and len(pins) == 44 and not {CLOSURE, ACCEPTANCE, 'qualified-evidence.json'}.intersection(pins)
            and all(re.fullmatch(r'(?:evidence/)?[a-z0-9][a-z0-9-]*\.json', name) and type(pin) is str
                    and re.fullmatch(r'[a-f0-9]{64}', pin) for name, pin in pins.items()), 'FOREIGN_CONSENT_CLOSED_RAW_GRAPH')
    metadata = closure['metadata_observations']
    reviews = closure['review_receipts']
    _fields(pins, {'operation.json': IDENTITY['packet_sha256'], EXIT: closure['operator_exit_receipt_sha256'],
                   OUTER: closure['outer_evidence_sha256'], CHILD: closure['child_sha256'],
                   'source-review.json': reviews['source'], 'literal-review.json': reviews['literal'],
                   'independent-fresh-metadata.json': metadata['preflight_sha256'],
                   'independent-live-metadata.json': metadata['live_sha256'],
                   'independent-closed-metadata.json': metadata['post_exit_sha256']}, 'FOREIGN_CONSENT_RAW_PRIMARY_PINS')
    blobs = {leaf: _read(folder / leaf, digest) for leaf, digest in pins.items()}
    blobs.update({CLOSURE: closure_bytes, ACCEPTANCE: _read(folder / ACCEPTANCE, ACCEPTANCE_SHA)})
    require(sum(map(len, blobs.values())) <= 22 * 1024 * 1024, 'FOREIGN_CONSENT_BOUNDED_CAPTURE')
    return closure, blobs


def _cases(child, proof, controls):
    _fields(controls, {'case_order': ORDER, 'completed_cases': 10, 'typed_ordered_child_operations': 231,
                       'table_count': 42, 'table_checkpoints': 12, 'fixture_rows_added': 4,
                       'all_after_rollback_table_fingerprints_equal_after_seed': True, 'closed_issuer_grants': 31,
                       'grant_fields_verified': 21, 'issuer_retention_counts': RETENTION,
                       'physical_guard': 'platform_private.consent_guard()'}, 'FOREIGN_CONSENT_EXACT_REVIEWED_OBSERVATIONS')
    results = child['results']
    _same(results, controls['matched_rollback_controls'], 'FOREIGN_CONSENT_EXACT_MATCHED_ROLLBACKS')
    require(len(results) == 10 and len(child['operations']) == 231, 'FOREIGN_CONSENT_EXACT_CHILD_COUNTS')
    states = child['table_observations']
    before, baseline, after_cases = (states[key] for key in ('before_seed', 'after_seed', 'after_cases'))
    tables = proof['full42_tables']
    _same(before, [{'table': table, 'count': 0, 'sha256': sha(b'[]')} for table in tables], 'FOREIGN_CONSENT_FRESH_TABLES')
    _same([row['table'] for row in baseline], tables, 'FOREIGN_CONSENT_EXACT_TABLE_ORDER')
    require(len(set(tables)) == len(baseline) == 42 and set(after_cases) == set(ORDER), 'FOREIGN_CONSENT_EXACT_TABLE_AND_CASE_SET')
    changed = [later for first, later in zip(before, baseline, strict=True) if first != later]
    require({row['table'] for row in changed} == {'app.users', 'app.user_security_profiles'}
            and all(type(row['count']) is int and row['count'] == 2 and row['sha256'] != sha(b'[]') for row in changed),
            'FOREIGN_CONSENT_ONLY_FOUR_SYNTHETIC_IDENTITY_ROWS')
    for result, (name, factor, state, line), count in zip(results, CASES, RETENTION, strict=True):
        hidden = state == 'P0002'
        _fields(result, {'case': name, 'factor': factor, 'status': 'PASS_EXACT_DENIED_ROLLBACK_ONLY',
                         'omitted_relation_only': hidden, 'alternate_content_present': name == 'foreign-content',
                         'app_and_issuer_closed': True, 'exact_case_residue_zero': True, 'bound_time_verified': True,
                         'tables_unchanged': 42, 'issued_grants_exact': count, 'original_triggers_verified': 100,
                         'native_catalog_unchanged': True}, 'FOREIGN_CONSENT_CASE_BOUNDARY')
        _same(result['diagnostic'], {'terminal_exit_3': True, 'before_marker_only': True, 'no_success_acknowledgment': True,
                                     'sqlstate': state, 'source_body_line': line, 'source_body_sha256': BODY,
                                     'source_statement': 'SQL statement' if hidden else 'RAISE',
                                     'native_location': 'exec_stmt_execsql@pl_exec.c:4378' if hidden else 'exec_stmt_raise@pl_exec.c:3897'},
              'FOREIGN_CONSENT_EXACT_NATIVE_FRAME')
        _same(after_cases[name], {'rows': baseline, 'excluded_issuer_grant_count': count}, 'FOREIGN_CONSENT_FULL42_PARITY')
    return results


def _proof(closure, blobs):
    claim_identity = {**IDENTITY, **TARGET, 'case_id': CASE, 'assertion_id': ASSERTION, 'status': RAW_PASS}
    reviewed = {**claim_identity, 'decision': DECISION, 'reviewer': '/root/consent_review',
                'operator_exit_code': 0, 'cleanup_verified': True}
    _fields(closure, {**reviewed, 'operator': '/root', 'source_author': '/root/track_fixture', 'fixture_run_id': FIXTURE,
                      'outer_status': OUTER_PASS, 'evidence_complete': True, 'verified_committed_packet_files': 496,
                      'verified_consent_sql_assets': 65, 'verified_evidence_files': 33, 'verified_generated_source8_members': 8},
            'FOREIGN_CONSENT_INDEPENDENT_CLOSURE')
    scope = closure['scope']
    _fields(scope, {'supported_assertion_ceiling': f'{CASE}/{ASSERTION}', 'posture': 'D', 'step20_active': False,
                    'assertion_promotions': 0, 'consent_positive_paths_qualified': False, 'legal_applicability_qualified': False,
                    'agegate_qualified': False, 'hosted_or_release_qualification': False}, 'FOREIGN_CONSENT_ONLY_ONE_ASSERTION')
    controls, native = (closure[key] for key in ('consent_foreign_controls', 'exact_native_and_ledger'))
    _fields(document(blobs[ACCEPTANCE]), {**reviewed, 'posture': 'D', 'step20_active': False, 'assertion_promotions': 0,
             'independent_closure_sha256': CLOSURE_SHA, 'outer_evidence_sha256': closure['outer_evidence_sha256'], 'scope': scope,
             'consent_foreign_controls': controls, 'exact_native_and_ledger': native,
             'file_sha256': {**closure['file_sha256'], CLOSURE: CLOSURE_SHA}}, 'FOREIGN_CONSENT_ACCEPTANCE_BINDING')
    _fields(closure['metadata_observations'], {'exact_after_exit_censuses': 2, 'database_commands': 0, 'docker_mutating_commands': 0},
            'FOREIGN_CONSENT_INDEPENDENT_CENSUS_SCOPE')
    closed = document(blobs['independent-closed-metadata.json'])['observation']
    _fields(closed, {'created_container': closure['created_container'], 'created_volume': closure['created_volume'],
                     'operator_exit_receipt_sha256': sha(blobs[EXIT]), 'outer_evidence_sha256': sha(blobs[OUTER]),
                     'live_metadata_sha256': closure['metadata_observations']['live_sha256']}, 'FOREIGN_CONSENT_EXACT_CLEANUP_OWNERSHIP')
    require(len(closed['observations']) == 2, 'FOREIGN_CONSENT_EXACT_CENSUS_COUNT')
    for observation in closed['observations']:
        _fields(observation, dict.fromkeys(('daemon_and_socket_exact', 'pinned_image_retained', 'container_name_absent',
                                            'volume_name_absent', 'current_run_and_scope_labels_absent', 'private_path_absent',
                                            'container_full_id_absent'), True), 'FOREIGN_CONSENT_EXACT_TARGET_ABSENT')

    plan, exit_record, outer, child = (document(blobs[name]) for name in ('operation.json', EXIT, OUTER, CHILD))
    _fields(plan, {'source': {'commit': IDENTITY['source_commit'], 'tree': IDENTITY['source_tree']}, 'run_id': IDENTITY['run_id'],
                   'posture': 'D', 'assertion_promotions': 0, 'candidate_adoption': False}, 'FOREIGN_CONSENT_EXACT_PLAN')
    section = plan['consent_foreign']
    _fields(section, {'status': 'NOT_RUN', 'fresh_live_noop_required': True,
                      'active_child_roles': ['postgres', 'wa_context_issuer', 'wa_app_runtime']}, 'FOREIGN_CONSENT_EXACT_ROLES')
    proof = section['recipe']
    recipe_sha = closure['consent_recipe_sha256']
    require(sha(_canonical(proof)) == section['recipe_sha256'] == recipe_sha, 'FOREIGN_CONSENT_EXACT_RECIPE_BYTES')
    _fields(proof, {'case_id': CASE, 'assertion_id': ASSERTION, 'assertion_expected_sha256': EXPECTED, 'fixture_run_id': FIXTURE,
                    'status': 'NOT_RUN', 'grants_maximum': 31, 'source8_history_sha256': [APP_SQL, APPEND]},
            'FOREIGN_CONSENT_EXPECTED_ASSERTION')
    _same([(row['name'], row['factor']) for row in proof['cases']], [(name, factor) for name, factor, _, _ in CASES],
          'FOREIGN_CONSENT_EXACT_RECIPE_CASES')
    _fields(exit_record, {**IDENTITY, 'observer': '/root', 'method': 'ACTUAL_OPERATING_PROCESS_EXIT', 'exit_code': 0,
                          'stdout_status': OUTER_PASS, 'consent_status': RAW_PASS, 'cleanup_verified': True,
                          'evidence_complete': True, 'persistence_failure': False, 'first_reported_failure': None,
                          'outer_evidence_sha256': sha(blobs[OUTER])}, 'FOREIGN_CONSENT_ACTUAL_PROCESS_EXIT')
    _fields(outer, {**TARGET, 'run_id': IDENTITY['run_id'], 'approved_commit': IDENTITY['source_commit'],
                     'approved_tree': IDENTITY['source_tree'], 'approved_packet_sha256': IDENTITY['packet_sha256'],
                     'status': OUTER_PASS, 'unexpected': [], 'immutable_source_postcheck': 'PASS',
                     'cleanup': 'EXACT_CONTAINER_VOLUME_AND_PRIVATE_SECRET_ABSENT', 'cleanup_full_container_identity_absent': True},
            'FOREIGN_CONSENT_EXACT_OWNER_CLOSURE')
    require(outer['transport']['unknown_closure'] is False, 'FOREIGN_CONSENT_TRANSPORT_CLOSED')
    _fields(outer['consent_foreign'], {'status': RAW_PASS, 'cases_observed': 10, 'entered_after_same_live_full8_noop': True,
             'postcheck': 'PASS_NATIVE_AND_FULL8_LEDGER_AFTER_FOREIGN_CONSENT', 'native_sha256': native['native_catalog_sha256'],
             'child_receipt': {'path': CHILD.removeprefix('evidence/'), 'sha256': sha(blobs[CHILD]), 'bytes': len(blobs[CHILD])}},
            'FOREIGN_CONSENT_EXACT_CHILD_REFERENCE')
    _fields(child, {**claim_identity, 'fixture_run_id': FIXTURE, 'consent_recipe_sha256': recipe_sha, 'case_order': ORDER,
                     'first_failure': None, 'evidence_complete': True, 'remote_outcome_unconfirmed': False,
                     'complete_final_client_closure': True, 'assertion_promotions': 0, 'posture': 'D'}, 'FOREIGN_CONSENT_VISIBLE_CHILD_PASS')
    _fields(native, {'initial_and_append_checksums': [APP_SQL, APPEND], 'native_snapshot_count': 9, 'native_checks_replayed': 29089,
                     'expression_observations_revalidated': 416, 'ledger_checks_replayed': 22, 'real_migration_history_rows': 2,
                     'complete_native_snapshots_identical': True, 'full8_ledger_fingerprints_unchanged': True},
            'FOREIGN_CONSENT_EXACT_NATIVE_AND_LEDGER')
    return _cases(child, proof, controls), native


def derive_bytes(root):
    """Derive the one qualified assertion from the exact pinned archive."""
    try:
        closure, blobs = _capture(Path(root).resolve(strict=True))
        controls, native = _proof(closure, blobs)
    except (KeyError, TypeError, IndexError, OSError, RecursionError):
        raise EvidenceFailure('FOREIGN_CONSENT_CLOSED_EVIDENCE_SHAPE') from None
    record = {'schema': 'workinants.cloud-foreign-consent-qualified-evidence.v1', **IDENTITY,
              'actual_result': KIND, 'raw_runtime_result': RAW_PASS, 'database_posture': 'D',
              'application_sql_sha256': APP_SQL, 'migration_history': [APP_SQL, APPEND],
              'input_files_sha256': {leaf: sha(raw) for leaf, raw in blobs.items()}, 'native_and_ledger': native,
              'evidence_limit': LIMIT, 'claims': [{'case_id': CASE, 'assertion_id': ASSERTION, 'status': 'PASS',
                'expected_assertion_sha256': EXPECTED, 'qualification_scope': SCOPE, 'qualification_limit': LIMIT,
                'matched_rollback_controls': controls, 'full42_checkpoints': 12, 'closed_issuer_grants': 31}]}
    return (json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + '\n').encode('utf8')


def is_reference(row):
    return (row.get('evidence_path') == DERIVED or row.get('run_id') == IDENTITY['run_id']
            or row.get('evidence_sha256') == DERIVED_SHA or row.get('actual_result') == KIND)


def links():
    evidence = {**IDENTITY, 'evidence_path': DERIVED, 'evidence_sha256': DERIVED_SHA, 'qualification_scope': SCOPE}
    execution = {**evidence, 'actual_result': KIND}
    return {**evidence, 'case_id': CASE, 'assertion_id': ASSERTION, 'status': 'PASS', 'expected_assertion_sha256': EXPECTED,
            'application_sql_sha256': APP_SQL, 'json_pointer': '/claims/0', 'qualification_limit': LIMIT}, execution


def propose_ledger_delta(previous, derived):
    """Append the one claim and one execution to any compatible current ledger."""
    require(type(derived) is bytes and sha(derived) == DERIVED_SHA, 'FOREIGN_CONSENT_EXACT_QUALIFIED_BYTES')
    ledger = document(previous)
    require(type(ledger) is dict and all(type(ledger.get(key)) is list and all(type(row) is dict for row in ledger[key])
                                       for key in ('assertions', 'executions')), 'FOREIGN_CONSENT_PRIOR_LEDGER_SHAPE')
    require(not any(map(is_reference, ledger['assertions'] + ledger['executions']))
            and all((row['case_id'], row['assertion_id']) != (CASE, ASSERTION) for row in ledger['assertions']),
            'FOREIGN_CONSENT_NEW_ASSERTION_AND_EXECUTION_ONLY')
    row, execution = links()
    ledger['assertions'].append(row)
    ledger['executions'].append(execution)
    return ledger


class QualificationBatch:
    def __init__(self, root, ledger):
        self.root = Path(root).resolve(strict=True)
        self.raw = _read(self.root / DERIVED, DERIVED_SHA)
        require(self.raw == derive_bytes(self.root), 'FOREIGN_CONSENT_DERIVED_BYTES_CLOSED')
        self.row, execution = links()
        _same([row for row in ledger['assertions'] if is_reference(row)], [self.row], 'FOREIGN_CONSENT_ONE_MAPPED_ASSERTION')
        _same([row for row in ledger['executions'] if is_reference(row)], [execution], 'FOREIGN_CONSENT_ONE_MAPPED_EXECUTION')
        self.claimed = False
        self.closed = False
        self.failure = None

    def _reject(self, error):
        self.failure = self.failure or str(error)
        raise EvidenceFailure(self.failure) from None

    def validate_claim(self, execution, row):
        try:
            require(self.failure is None and not self.claimed and not self.closed, 'FOREIGN_CONSENT_ONE_CLAIM_USE')
            _same(row, self.row, 'FOREIGN_CONSENT_ASSERTION_AND_POINTER')
            _same(execution, document(self.raw), 'FOREIGN_CONSENT_EXACT_EXECUTION_PROOF')
            self.claimed = True
        except EvidenceFailure as error:
            self._reject(error)

    def verify_unchanged(self):
        try:
            require(self.failure is None and self.claimed and not self.closed, 'FOREIGN_CONSENT_FINAL_CLAIM_REQUIRED')
            require(_read(self.root / DERIVED, DERIVED_SHA) == self.raw == derive_bytes(self.root), 'FOREIGN_CONSENT_ALL_BYTES_CLOSED')
            self.closed = True
        except EvidenceFailure as error:
            self._reject(error)
