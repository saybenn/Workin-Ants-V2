"""Admit the independently reviewed Cloud AgeGate adversarial assertion."""

import json
from pathlib import Path
import re

from local_f0_cloud_consent_evidence import EvidenceFailure, _canonical, _fields, _read, _same, document, require, sha


ASSET = 'context/reconciliation/cloud-phase0-evidence/2026-11-27/agegate-immutable-f85ad3c6'
DERIVED = f'{ASSET}/qualified-evidence.json'
DERIVED_SHA = 'b80f1e0d8117afc8c6f7207758aac513c6e51f7e868d09ba952d7eb6be719e24'
KIND = 'DERIVED_REVIEWED_CLOUD_AGEGATE_IMMUTABLE_ADVERSARIAL_ASSERTION_ONLY'
CASE = 'P0C-IMMUTABLE-01'
ASSERTION = 'vector.AGE-APPEND.adversarial'
EXPECTED = 'ba9e777a5f813efec1fb5872f59e910afd34a001d7e7e4cf856ef155c27a7849'
APP_SQL = '5ae39abf991f9c189e367eb6ab6968b0ad50836bf4220ac27ef8c18306ac26ad'
APPEND = '49c3345c281d8ef62355d5392d02085d5fdfa71f7193e7e0bd4264562c33cfb7'
IDENTITY = {
    'run_id': 'f85ad3c6-bbe9-402d-8440-49d0aa3569f7',
    'source_commit': '81b6c4fd4283f3c2272a69acbb8d4f6b7158286d',
    'source_tree': '4101ad33d03e9f479213130413baf9f0e8a66e4a',
    'packet_sha256': '4020888e12a500de3796c7161e1a6f7e91b5c676a288718b518cfbf9c610d158',
}
TARGET = {'container_id': '376a0f1fc4099ae59c52f9e61f2633715b9d598a8b6228a9d0be22e98c23b227',
          'volume_created_at': '2026-11-29T03:12:14Z'}
CONTROLS = (
    ('attempt-result-rewrite', 'UPDATE', 'app.age_gate_attempts'),
    ('attempt-delete', 'DELETE', 'app.age_gate_attempts'),
    ('block-extension', 'UPDATE', 'app.age_gate_blocks'),
    ('block-delete', 'DELETE', 'app.age_gate_blocks'),
)
ORDER = [name for name, _, _ in CONTROLS]
SOURCE_TABLES = {'app.age_gate_attempts', 'app.age_gate_blocks', 'app.user_security_profiles', 'app.users'}
RAW_PASS = 'PASS_FOUR_AGEGATE_NATIVE_APP_ACL_DENIALS_ONLY'
OUTER_PASS = 'PASS_MACHINERY_SUBSET_ONLY'
CLOSURE = 'independent-closure.json'
CLOSURE_SHA = '84d42b0e39aa13a149bdd08a76ab6027ba867b178110673129ed0be139e81431'
ACCEPTANCE = 'acceptance.json'
ACCEPTANCE_SHA = 'a569e3c1b1a0a6fc39c8ce282edbc8cd658829a7e9067fbfdb547ccb415d75ef'
CHILD = 'evidence/noop-agegate-immutable-results.json'
OUTER = 'evidence/run-evidence.json'
EXIT = 'operation-exit.json'
SCOPE = ('Four restricted App UPDATE and DELETE denials on retained synthetic AgeGate attempt and block evidence, '
         'including in-place block extension, on reviewed Cloud source8.')
LIMIT = ('PostgreSQL denied all four statements at the App table ACL before any physical guard executed. '
         'The result qualifies only this adversarial assertion. AgeGate append, eligibility, current policy, hosting, '
         'and release qualification remain outside its scope.')
MAX_CAPTURE = 22 * 1024 * 1024


def _capture(root):
    folder = root / ASSET
    closure_bytes = _read(folder / CLOSURE, CLOSURE_SHA)
    closure = document(closure_bytes)
    pins = closure['file_sha256']
    require(type(pins) is dict and len(pins) == 44 and not {CLOSURE, ACCEPTANCE, 'qualified-evidence.json'}.intersection(pins)
            and all(re.fullmatch(r'(?:evidence/)?[a-z0-9][a-z0-9-]*\.json', name) and type(digest) is str
                    and re.fullmatch(r'[a-f0-9]{64}', digest) for name, digest in pins.items()), 'AGEGATE_IMMUTABLE_CLOSED_RAW_GRAPH')
    metadata = closure['metadata_observations']
    reviews = closure['source_and_literal_reviews']
    _fields(pins, {'operation.json': IDENTITY['packet_sha256'], EXIT: closure['operator_exit_receipt_sha256'],
                   OUTER: closure['outer_evidence_sha256'], CHILD: closure['child_sha256'],
                   'independent-fresh-metadata.json': metadata['fresh_sha256'],
                   'independent-live-metadata.json': metadata['live_sha256'],
                   'independent-closed-metadata.json': metadata['closed_sha256'],
                   'source-review.json': reviews['source'], 'literal-review.json': reviews['literal']},
            'AGEGATE_IMMUTABLE_PRIMARY_RAW_HASHES')
    blobs = {name: _read(folder / name, digest) for name, digest in pins.items()}
    blobs[CLOSURE] = closure_bytes
    blobs[ACCEPTANCE] = _read(folder / ACCEPTANCE, ACCEPTANCE_SHA)
    require(sum(map(len, blobs.values())) <= MAX_CAPTURE, 'AGEGATE_IMMUTABLE_RAW_CAPTURE_SIZE')
    return closure, blobs


def _controls(child, closure, recipe):
    summary = closure['agegate_adversarial']
    _fields(summary, {'case_order': ORDER, 'completed_cases': 4, 'fixture_rows_added': 4,
                      'typed_ordered_child_operations': 39, 'unchanged_business_tables_after_each': 42,
                      'verified_full42_checkpoints': 6, 'original_triggers_verified': 100, 'closed_issuer_grants': 0,
                      'native_sqlstate': '42501', 'native_location': 'aclcheck_error@aclchk.c'},
            'AGEGATE_IMMUTABLE_EXACT_OBSERVATION_COUNTS')
    results = child['results']
    _same(results, summary['matched_rollback_controls'], 'AGEGATE_IMMUTABLE_MAPPED_ROLLBACKS')
    require(len(results) == 4 and len(child['operations']) == 39, 'AGEGATE_IMMUTABLE_RAW_CHILD_COUNTS')
    unborn, seeded = child['unborn'], child['seeded']['full42']
    _same([row['table'] for row in unborn], recipe['full42_tables'], 'AGEGATE_IMMUTABLE_UNBORN_FULL42_ORDER')
    _same([row['table'] for row in seeded], recipe['full42_tables'], 'AGEGATE_IMMUTABLE_SEEDED_FULL42_ORDER')
    require(len(unborn) == len(set(recipe['full42_tables'])) == len(seeded) == 42
            and all(before['count'] == 0 and after['count'] == (1 if before['table'] in SOURCE_TABLES else 0)
                    for before, after in zip(unborn, seeded, strict=True)), 'AGEGATE_IMMUTABLE_OWNER_FIXTURE_ONLY')
    require({before['table'] for before, after in zip(unborn, seeded, strict=True) if before != after} == SOURCE_TABLES,
            'AGEGATE_IMMUTABLE_EXACT_FOUR_TABLES_SEEDED')
    _fields(child['seeded']['fixture'], dict.fromkeys(('attempt_exact', 'block_exact', 'same_setup_xid',
                                                      'security_profile_exact', 'user_exact'), True),
            'AGEGATE_IMMUTABLE_EXACT_FIXTURE')
    require(set(child['readbacks']) == set(ORDER), 'AGEGATE_IMMUTABLE_EXACT_CASE_READBACK_SET')
    for result, (name, verb, table) in zip(results, CONTROLS, strict=True):
        _fields(result, {'case': name, 'verb': verb, 'status': 'PASS_EXACT_APP_TABLE_ACL_ROLLBACK',
                         **dict.fromkeys(('all_100_triggers_restored', 'all_other_clients_absent', 'app_backend_absent',
                                          'native_catalog_unchanged', 'same_app_tuple'), True)},
                'AGEGATE_IMMUTABLE_EXACT_CASE_ROLLBACK')
        _same(result['diagnostic'], {'before_marker_only': True, 'native_gate': 'TABLE',
                                     'native_location': 'aclcheck_error@aclchk.c', 'native_object': table,
                                     'no_success_acknowledgment': True, 'source_position_verified': False,
                                     'sqlstate': '42501', 'terminal_client_exit_3': True},
              'AGEGATE_IMMUTABLE_EXACT_APP_ACL_DIAGNOSTIC')
        _fields(result['acl'], {'login_exact': True, 'role_is_restricted': True, 'relation_rls_forced': True,
                                'update_table': False, 'update_any_column': False, 'delete_table': False},
                'AGEGATE_IMMUTABLE_RESTRICTED_APP_ACL')
        _same(result['after'], child['seeded'], 'AGEGATE_IMMUTABLE_ALL_42_TABLES_UNCHANGED')
        _same(child['readbacks'][name], result['after'], 'AGEGATE_IMMUTABLE_CASE_READBACK')
    return [{key: value for key, value in result.items() if key != 'after'} for result in results]


def _proof(closure, blobs):
    _fields(closure, {**IDENTITY, **TARGET, 'case_id': CASE, 'assertion_id': ASSERTION,
                      'decision': 'EXACT_FOUR_AGEGATE_NATIVE_APP_ACL_DENIALS_AND_CLEANUP_VERIFIED', 'status': RAW_PASS,
                      'operator': '/root', 'source_author': '/root/track_fixture', 'reviewer': '/root/age_review',
                      'outer_status': OUTER_PASS, 'operator_exit_code': 0, 'evidence_complete': True,
                      'cleanup_verified': True, 'verified_committed_packet_files': 490, 'verified_evidence_files': 33,
                      'verified_agegate_sql_assets': 12, 'verified_generated_source8_members': 8},
            'AGEGATE_IMMUTABLE_INDEPENDENT_CLOSURE')
    _fields(closure['scope'], {'supported_assertion_ceiling': f'{CASE}/{ASSERTION}', 'assertion_promotions': 0,
                               'posture': 'D', 'step20_active': False, 'agegate_append_qualified': False,
                               'eligibility_or_current_policy_qualified': False, 'physical_guard_reached': False,
                               'hosted_or_release_qualification': False}, 'AGEGATE_IMMUTABLE_ONLY_ONE_ASSERTION')
    metadata = closure['metadata_observations']
    _fields(metadata, {'database_commands': 0, 'docker_mutating_commands': 0}, 'AGEGATE_IMMUTABLE_METADATA_READ_ONLY')
    require(len(metadata['observations']) == 2, 'AGEGATE_IMMUTABLE_TWO_CLOSE_OBSERVATIONS')
    for observation in metadata['observations']:
        _fields(observation, dict.fromkeys(('container_full_id_absent', 'container_name_absent',
                                            'current_run_and_scope_labels_absent', 'daemon_and_socket_exact',
                                            'pinned_image_retained', 'private_path_absent', 'volume_name_absent'), True),
                'AGEGATE_IMMUTABLE_EXACT_TARGET_ABSENT')
    accepted = document(blobs[ACCEPTANCE])
    _fields(accepted, {**IDENTITY, **TARGET, 'case_id': CASE, 'assertion_id': ASSERTION, 'status': RAW_PASS,
                       'decision': closure['decision'], 'reviewer': closure['reviewer'], 'operator_exit_code': 0,
                       'cleanup_verified': True, 'posture': 'D', 'step20_active': False, 'assertion_promotions': 0,
                       'outer_evidence_sha256': closure['outer_evidence_sha256'],
                       'independent_closure_sha256': CLOSURE_SHA, 'scope': closure['scope'],
                       'agegate_adversarial': closure['agegate_adversarial'],
                       'exact_native_and_ledger': closure['exact_native_and_ledger'],
                       'file_sha256': {**closure['file_sha256'], CLOSURE: CLOSURE_SHA}}, 'AGEGATE_IMMUTABLE_ACCEPTANCE_BINDING')

    plan, exit_record, outer, child = (document(blobs[name]) for name in ('operation.json', EXIT, OUTER, CHILD))
    _fields(plan, {'source': {'commit': IDENTITY['source_commit'], 'tree': IDENTITY['source_tree']},
                   'run_id': IDENTITY['run_id'], 'posture': 'D', 'assertion_promotions': 0,
                   'candidate_adoption': False}, 'AGEGATE_IMMUTABLE_EXACT_PLAN')
    section = plan['agegate_immutable']
    _fields(section, {'status': 'NOT_RUN', 'fresh_live_noop_required': True,
                      'active_child_roles': ['postgres', 'wa_app_runtime']}, 'AGEGATE_IMMUTABLE_PLAN_ROLE_BOUNDARY')
    recipe = section['recipe']
    require(sha(_canonical(recipe)) == section['recipe_sha256'] == closure['agegate_recipe_sha256'],
            'AGEGATE_IMMUTABLE_EXACT_RECIPE_BYTES')
    _fields(recipe, {'case_id': CASE, 'assertion_id': ASSERTION, 'assertion_expected_sha256': EXPECTED,
                     'status': 'NOT_RUN', 'posture': 'D', 'assertion_promotions': 0, 'issuer_grants': 0,
                     'source8_history_sha256': [APP_SQL, APPEND]}, 'AGEGATE_IMMUTABLE_EXPECTED_ASSERTION')
    require(set(recipe['setup_only_owner_commit_tables']) == SOURCE_TABLES, 'AGEGATE_IMMUTABLE_PLAN_FIXTURE_ONLY')
    _same([(row['name'], row['verb'], row['table'], row['login'], row['expected_sqlstate']) for row in recipe['cases']],
          [(name, verb, table, 'wa_app_runtime', '42501') for name, verb, table in CONTROLS],
          'AGEGATE_IMMUTABLE_EXACT_RECIPE_ORDER')
    _fields(exit_record, {**IDENTITY, 'observer': '/root', 'method': 'ACTUAL_OPERATING_PROCESS_EXIT', 'exit_code': 0,
                          'stdout_status': OUTER_PASS, 'agegate_status': RAW_PASS, 'evidence_complete': True,
                          'persistence_failure': False, 'first_reported_failure': None,
                          'outer_evidence_sha256': sha(blobs[OUTER])}, 'AGEGATE_IMMUTABLE_DIRECT_EXIT')
    _fields(outer, {**TARGET, 'run_id': IDENTITY['run_id'], 'approved_commit': IDENTITY['source_commit'],
                     'approved_tree': IDENTITY['source_tree'], 'approved_packet_sha256': IDENTITY['packet_sha256'],
                     'status': OUTER_PASS, 'unexpected': [], 'immutable_source_postcheck': 'PASS',
                     'all_source_and_external_inputs_preserved_after_run': True,
                     'cleanup': 'EXACT_CONTAINER_VOLUME_AND_PRIVATE_SECRET_ABSENT',
                     'cleanup_full_container_identity_absent': True}, 'AGEGATE_IMMUTABLE_EXACT_OUTER')
    require(outer['transport']['unknown_closure'] is False, 'AGEGATE_IMMUTABLE_TRANSPORT_CLOSED')
    _fields(outer['agegate_immutable'], {'status': RAW_PASS, 'child_status': RAW_PASS, 'cases_observed': 4,
             'assertion_promotions': 0, 'entered_after_same_live_full8_noop': True,
             'postcheck': 'PASS_NATIVE_AND_FULL8_LEDGER_AFTER_AGEGATE', 'cid': TARGET['container_id'],
             'volume_created_at': TARGET['volume_created_at'], 'native_sha256': closure['full_native_baseline_sha256'],
             'child_receipt': {'path': CHILD.removeprefix('evidence/'), 'bytes': len(blobs[CHILD]), 'sha256': sha(blobs[CHILD])}},
            'AGEGATE_IMMUTABLE_BOUND_CHILD')
    _fields(child, {**IDENTITY, **TARGET, 'case_id': CASE, 'assertion_id': ASSERTION, 'status': RAW_PASS,
                     'agegate_recipe_sha256': closure['agegate_recipe_sha256'], 'case_order': ORDER,
                     'first_failure': None, 'evidence_complete': True, 'remote_outcome_unconfirmed': False,
                     'current_stage': 'COMPLETE', 'current_case': None, 'complete_final_client_closure': True,
                     'assertion_promotions': 0, 'posture': 'D',
                     'full_native_baseline_sha256': closure['full_native_baseline_sha256']},
            'AGEGATE_IMMUTABLE_VISIBLE_CHILD_PASS')
    native = closure['exact_native_and_ledger']
    _fields(native, {'source8_migration_checksums': [APP_SQL, APPEND], 'native_snapshot_count': 9,
                     'native_checks_replayed': 29089, 'expression_observations_revalidated': 416,
                     'ledger_checks_replayed': 22, 'real_migration_history_rows': 2,
                     'native_catalog_sha256': closure['full_native_baseline_sha256'],
                     'complete_native_snapshots_identical': True, 'full8_ledger_fingerprints_unchanged': True},
            'AGEGATE_IMMUTABLE_REVIEWED_NATIVE_AND_LEDGER')
    return _controls(child, closure, recipe), native


def derive_bytes(root):
    """Derive one normalized claim from the pinned closure and raw files."""
    try:
        closure, blobs = _capture(Path(root).resolve(strict=True))
        controls, native = _proof(closure, blobs)
    except (KeyError, TypeError, IndexError, OSError, RecursionError):
        raise EvidenceFailure('AGEGATE_IMMUTABLE_CLOSED_EVIDENCE_SHAPE') from None
    record = {'schema': 'workinants.cloud-agegate-immutable-adversarial-qualified-evidence.v1', **IDENTITY,
              'actual_result': KIND, 'raw_runtime_result': RAW_PASS, 'database_posture': 'D',
              'application_sql_sha256': APP_SQL, 'migration_history': [APP_SQL, APPEND],
              'input_files_sha256': {name: sha(raw) for name, raw in blobs.items()}, 'native_and_ledger': native,
              'evidence_limit': LIMIT, 'claims': [{'case_id': CASE, 'assertion_id': ASSERTION, 'status': 'PASS',
                'expected_assertion_sha256': EXPECTED, 'qualification_scope': SCOPE, 'qualification_limit': LIMIT,
                'matched_rollback_controls': controls, 'fixture_rows_added': 4, 'unchanged_business_tables_after_each': 42,
                'verified_full42_checkpoints': 6, 'closed_issuer_grants': 0}]}
    return (json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + '\n').encode('utf8')


def is_reference(row):
    return (row.get('evidence_path') == DERIVED or row.get('run_id') == IDENTITY['run_id']
            or row.get('evidence_sha256') == DERIVED_SHA or row.get('actual_result') == KIND)


def links():
    evidence = {**IDENTITY, 'evidence_path': DERIVED, 'evidence_sha256': DERIVED_SHA, 'qualification_scope': SCOPE}
    execution = {**evidence, 'actual_result': KIND}
    row = {**evidence, 'case_id': CASE, 'assertion_id': ASSERTION, 'status': 'PASS', 'expected_assertion_sha256': EXPECTED,
           'application_sql_sha256': APP_SQL, 'json_pointer': '/claims/0', 'qualification_limit': LIMIT}
    return row, execution


def propose_ledger_delta(previous, derived):
    """Keep the prior ledger and append the one exact assertion and execution."""
    require(type(derived) is bytes and sha(derived) == DERIVED_SHA, 'AGEGATE_IMMUTABLE_EXACT_QUALIFIED_BYTES')
    ledger = document(previous)
    require(type(ledger) is dict and all(type(ledger.get(key)) is list and all(type(row) is dict for row in ledger[key])
                                       for key in ('assertions', 'executions')), 'AGEGATE_IMMUTABLE_PRIOR_LEDGER_SHAPE')
    require(not any(map(is_reference, ledger['assertions'] + ledger['executions']))
            and all((item['case_id'], item['assertion_id']) != (CASE, ASSERTION) for item in ledger['assertions']),
            'AGEGATE_IMMUTABLE_NEW_ASSERTION_AND_EXECUTION_ONLY')
    row, execution = links()
    ledger['assertions'].append(row)
    ledger['executions'].append(execution)
    return ledger


class QualificationBatch:
    def __init__(self, root, ledger):
        self.root = Path(root).resolve(strict=True)
        self.raw = _read(self.root / DERIVED, DERIVED_SHA)
        require(self.raw == derive_bytes(self.root), 'AGEGATE_IMMUTABLE_DERIVED_BYTES_CLOSED')
        self.row, execution = links()
        _same([row for row in ledger['assertions'] if is_reference(row)], [self.row], 'AGEGATE_IMMUTABLE_ONE_MAPPED_ASSERTION')
        _same([row for row in ledger['executions'] if is_reference(row)], [execution], 'AGEGATE_IMMUTABLE_ONE_MAPPED_EXECUTION')
        self.claimed = False
        self.closed = False
        self.failure = None

    def _reject(self, error):
        self.failure = self.failure or str(error)
        raise EvidenceFailure(self.failure) from None

    def validate_claim(self, execution, row):
        try:
            require(self.failure is None and not self.claimed and not self.closed, 'AGEGATE_IMMUTABLE_ONE_CLAIM_USE')
            _same(row, self.row, 'AGEGATE_IMMUTABLE_ASSERTION_AND_POINTER')
            _same(execution, document(self.raw), 'AGEGATE_IMMUTABLE_EXACT_EXECUTION_PROOF')
            self.claimed = True
        except EvidenceFailure as error:
            self._reject(error)

    def verify_unchanged(self):
        try:
            require(self.failure is None and self.claimed and not self.closed, 'AGEGATE_IMMUTABLE_FINAL_CLAIM_REQUIRED')
            require(_read(self.root / DERIVED, DERIVED_SHA) == self.raw == derive_bytes(self.root),
                    'AGEGATE_IMMUTABLE_ALL_BYTES_CLOSED')
            self.closed = True
        except EvidenceFailure as error:
            self._reject(error)
