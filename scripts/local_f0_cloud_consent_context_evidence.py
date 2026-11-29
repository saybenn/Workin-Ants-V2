"""Admit the single independently reviewed four-case Cloud Consent assertion."""

import json
from pathlib import Path
import re

from local_f0_cloud_consent_evidence import EvidenceFailure, _canonical, _fields, _read, _same, document, require, sha


ASSET = 'context/reconciliation/cloud-phase0-evidence/2026-11-27/consent-context-9e65fe19'
DERIVED = f'{ASSET}/qualified-evidence.json'
DERIVED_SHA = 'f7b217bbe1529946b3ce279c139658861b0afeed0d219ed512961ff615f7886c'
KIND = 'DERIVED_REVIEWED_CLOUD_CONSENT_CONTEXT_ADVERSARIAL_ASSERTION_ONLY'
CASE = 'P0C-IMMUTABLE-01'
ASSERTION = 'vector.CONSENT-EMPTY.adversarial'
EXPECTED = '9986d460a1bc26c77838b77e39df1f78a614386369c64ea7bc30caa9b1dec8e0'
APP_SQL = '5ae39abf991f9c189e367eb6ab6968b0ad50836bf4220ac27ef8c18306ac26ad'
APPEND = '49c3345c281d8ef62355d5392d02085d5fdfa71f7193e7e0bd4264562c33cfb7'
IDENTITY = {
    'run_id': '9e65fe19-d9a3-401a-9fed-afb719a3a9bb',
    'source_commit': 'b31ae2a946aed05993503cf450503c1c01601ec5',
    'source_tree': 'fca16721c997730374b29922bdd5a1525c659cf5',
    'packet_sha256': '2db1d87c975a8790a65b60faaa8f26070824ee9e0912c45ad24316cd2c4d16c1',
}
FIXTURE = '10cdb0be-68b4-4a6d-94aa-525ab1cd2e20'
ORDER = ['null-context', 'empty-context', 'wrong-action', 'wrong-context-kind']
FACTORS = ['empty_unregistered_context', 'empty_unregistered_context', 'action_mismatch', 'context_kind_mismatch']
RAW_PASS = 'PASS_FOUR_EXACT_CONSENT_CONTEXT_ROLLBACK_DENIALS_ONLY'
OUTER_PASS = 'PASS_MACHINERY_SUBSET_ONLY'
CLOSURE = 'independent-closure.json'
CLOSURE_SHA = 'f4128bea58784c8fb678849cf719bdf00245f3d85e44ce686cb08a37a40e2193'
ACCEPTANCE = 'acceptance.json'
ACCEPTANCE_SHA = '7ca748f16b8292bc8a32d138b76bc17afdfb7a8840389648feb4404d41fb718f'
CHILD = 'evidence/noop-consent-context-adversarial-results.json'
OUTER = 'evidence/run-evidence.json'
EXIT = 'operation-exit.json'
SCOPE = 'Four restricted Consent proof denials on Cloud PostgreSQL source8 for NULL context, empty context, wrong action, and wrong context kind.'
LIMIT = 'Only the four synthetic guard rollback controls qualify. The 42-table fingerprints exclude the 12 separately committed issuer grants, verified independently of the rolled-back App transactions.'
MAX_CAPTURE = 22 * 1024 * 1024


def _capture(root):
    folder = root / ASSET
    closure_bytes = _read(folder / CLOSURE, CLOSURE_SHA)
    closure = document(closure_bytes)
    pins = closure['file_sha256']
    require(type(pins) is dict and len(pins) == 44 and not {CLOSURE, ACCEPTANCE, 'qualified-evidence.json'}.intersection(pins)
            and all(re.fullmatch(r'(?:evidence/)?[a-z0-9][a-z0-9-]*\.json', name) and type(digest) is str
                    and re.fullmatch(r'[a-f0-9]{64}', digest) for name, digest in pins.items()), 'CONSENT_CONTEXT_CLOSED_RAW_GRAPH')
    _fields(pins, {'operation.json': IDENTITY['packet_sha256'], EXIT: closure['operator_exit_receipt_sha256'],
                   OUTER: closure['outer_evidence_sha256'], CHILD: closure['child_sha256']}, 'CONSENT_CONTEXT_PRIMARY_RAW_HASHES')
    blobs = {name: _read(folder / name, digest) for name, digest in pins.items()}
    blobs[CLOSURE] = closure_bytes
    blobs[ACCEPTANCE] = _read(folder / ACCEPTANCE, ACCEPTANCE_SHA)
    require(sum(map(len, blobs.values())) <= MAX_CAPTURE, 'CONSENT_CONTEXT_RAW_CAPTURE_SIZE')
    return closure, blobs


def _proof(closure, blobs):
    _fields(closure, {**IDENTITY, 'fixture_run_id': FIXTURE, 'case_id': CASE, 'assertion_id': ASSERTION,
                      'decision': 'EXACT_FOUR_CONSENT_CONTEXT_DENIALS_AND_CLEANUP_VERIFIED', 'status': RAW_PASS,
                      'operator': '/root', 'source_author': '/root/track_fixture', 'reviewer': '/root/consent_review',
                      'outer_status': OUTER_PASS, 'operator_exit_code': 0, 'evidence_complete': True,
                      'cleanup_verified': True, 'verified_committed_packet_files': 486, 'verified_evidence_files': 33,
                      'verified_consent_sql_assets': 25, 'verified_generated_source8_members': 8}, 'CONSENT_CONTEXT_INDEPENDENT_CLOSURE')
    _fields(closure['scope'], {'supported_assertion_ceiling': f'{CASE}/{ASSERTION}', 'assertion_promotions': 0,
                               'posture': 'D', 'step20_activated': False, 'consent_positive_paths_qualified': False,
                               'agegate_qualified': False, 'legal_applicability_qualified': False,
                               'hosted_or_release_qualification': False}, 'CONSENT_CONTEXT_ONLY_ONE_ASSERTION')
    accepted = document(blobs[ACCEPTANCE])
    _fields(accepted, {**IDENTITY, 'case_id': CASE, 'assertion_id': ASSERTION, 'status': RAW_PASS,
                       'decision': closure['decision'], 'reviewer': closure['reviewer'], 'operator_exit_code': 0,
                       'cleanup_verified': True, 'posture': 'D', 'step20_active': False, 'assertion_promotions': 0,
                       'independent_closure_sha256': CLOSURE_SHA, 'scope': closure['scope'],
                       'file_sha256': {**closure['file_sha256'], CLOSURE: CLOSURE_SHA}}, 'CONSENT_CONTEXT_ACCEPTANCE_BINDING')

    plan, exit_record, outer, child = (document(blobs[name]) for name in ('operation.json', EXIT, OUTER, CHILD))
    _fields(plan, {'source': {key.removeprefix('source_'): IDENTITY[key] for key in ('source_commit', 'source_tree')},
                   'run_id': IDENTITY['run_id'], 'posture': 'D', 'assertion_promotions': 0,
                   'candidate_adoption': False}, 'CONSENT_CONTEXT_EXACT_PLAN')
    recipe = plan['consent_context_adversarial']['recipe']
    require(sha(_canonical(recipe)) == plan['consent_context_adversarial']['recipe_sha256'] == closure['consent_recipe_sha256'],
            'CONSENT_CONTEXT_EXACT_RECIPE_BYTES')
    _fields(recipe, {'case_id': CASE, 'assertion_id': ASSERTION, 'assertion_expected_sha256': EXPECTED, 'fixture_run_id': FIXTURE,
                     'runtime': 'NOT_RUN', 'grants_maximum': 12, 'source8_history_sha256': [APP_SQL, APPEND]},
            'CONSENT_CONTEXT_EXPECTED_ASSERTION')
    _same([(row['name'], row['single_guard_factor']) for row in recipe['cases']], list(zip(ORDER, FACTORS, strict=True)),
          'CONSENT_CONTEXT_EXACT_RECIPE_ORDER')
    _fields(exit_record, {**IDENTITY, 'observer': '/root', 'method': 'ACTUAL_OPERATING_PROCESS_EXIT', 'exit_code': 0,
                          'stdout_status': OUTER_PASS, 'consent_status': RAW_PASS, 'evidence_complete': True,
                          'persistence_failure': False, 'first_reported_failure': None,
                          'outer_evidence_sha256': sha(blobs[OUTER])}, 'CONSENT_CONTEXT_DIRECT_EXIT')
    _fields(outer, {'run_id': IDENTITY['run_id'], 'approved_commit': IDENTITY['source_commit'], 'approved_tree': IDENTITY['source_tree'],
                     'approved_packet_sha256': IDENTITY['packet_sha256'], 'status': OUTER_PASS, 'unexpected': [],
                     'immutable_source_postcheck': 'PASS', 'cleanup': 'EXACT_CONTAINER_VOLUME_AND_PRIVATE_SECRET_ABSENT',
                     'cleanup_full_container_identity_absent': True}, 'CONSENT_CONTEXT_EXACT_OUTER')
    require(outer['transport']['unknown_closure'] is False, 'CONSENT_CONTEXT_TRANSPORT_CLOSED')
    _fields(outer['consent_context_adversarial'], {'status': RAW_PASS, 'cases_observed': 4,
             'entered_after_same_live_full8_noop': True, 'postcheck': 'PASS_CATALOG_AND_FULL_LEDGER_AFTER_CONSENT',
             'child_receipt': {'path': CHILD.removeprefix('evidence/'), 'bytes': len(blobs[CHILD]), 'sha256': sha(blobs[CHILD])}},
            'CONSENT_CONTEXT_BOUND_CHILD')
    _fields(child, {**IDENTITY, 'case_id': CASE, 'assertion_id': ASSERTION, 'fixture_run_id': FIXTURE, 'status': RAW_PASS,
                     'case_order': ORDER, 'first_failure': None, 'evidence_complete': True, 'remote_outcome_unconfirmed': False,
                     'complete_final_client_closure': True, 'assertion_promotions': 0, 'posture': 'D'}, 'CONSENT_CONTEXT_VISIBLE_CHILD_PASS')
    controls = closure['consent_controls']
    results = child['results']
    _same(results, controls['matched_rollback_controls'], 'CONSENT_CONTEXT_MAPPED_EXACT_ROLLBACKS')
    _fields(controls, {'case_order': ORDER, 'completed_cases': 4, 'typed_ordered_child_operations': 88, 'table_count': 42,
                        'table_checkpoints': 6, 'closed_issuer_grants': 12, 'grant_fields_verified': 21,
                        'issuer_retention_counts': [3, 6, 9, 12]}, 'CONSENT_CONTEXT_EXACT_OBSERVATION_COUNTS')
    require(len(child['operations']) == 88 and len(results) == 4, 'CONSENT_CONTEXT_RAW_CHILD_COUNTS')
    native = closure['exact_native_and_ledger']
    _fields(native, {'initial_and_append_checksums': [APP_SQL, APPEND], 'native_snapshot_count': 9, 'native_checks_replayed': 29089,
                     'expression_observations_revalidated': 416, 'ledger_checks_replayed': 22, 'real_migration_history_rows': 2,
                     'full8_ledger_fingerprints_unchanged_through_consent': True}, 'CONSENT_CONTEXT_REVIEWED_NATIVE_AND_LEDGER')
    return results, native


def derive_bytes(root):
    """Derive the exact normalized claim from the pinned independent result and raw files."""
    try:
        closure, blobs = _capture(Path(root).resolve(strict=True))
        controls, native = _proof(closure, blobs)
    except (KeyError, TypeError, IndexError, OSError, RecursionError):
        raise EvidenceFailure('CONSENT_CONTEXT_CLOSED_EVIDENCE_SHAPE') from None
    record = {'schema': 'workinants.cloud-consent-context-adversarial-qualified-evidence.v1', **IDENTITY,
              'actual_result': KIND, 'raw_runtime_result': RAW_PASS, 'database_posture': 'D',
              'application_sql_sha256': APP_SQL, 'migration_history': [APP_SQL, APPEND],
              'input_files_sha256': {name: sha(raw) for name, raw in blobs.items()}, 'native_and_ledger': native,
              'evidence_limit': LIMIT, 'claims': [{'case_id': CASE, 'assertion_id': ASSERTION, 'status': 'PASS',
                  'expected_assertion_sha256': EXPECTED, 'qualification_scope': SCOPE, 'qualification_limit': LIMIT,
                  'matched_rollback_controls': controls}]}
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
    """Keep the prior ledger and append the one exact new row and execution."""
    require(type(derived) is bytes and sha(derived) == DERIVED_SHA, 'CONSENT_CONTEXT_EXACT_QUALIFIED_BYTES')
    ledger = document(previous)
    require(type(ledger) is dict and all(type(ledger.get(key)) is list and all(type(row) is dict for row in ledger[key])
                                       for key in ('assertions', 'executions')), 'CONSENT_CONTEXT_PRIOR_LEDGER_SHAPE')
    require(not any(map(is_reference, ledger['assertions'] + ledger['executions']))
            and all((item['case_id'], item['assertion_id']) != (CASE, ASSERTION) for item in ledger['assertions']),
            'CONSENT_CONTEXT_NEW_ASSERTION_AND_EXECUTION_ONLY')
    row, execution = links()
    ledger['assertions'].append(row)
    ledger['executions'].append(execution)
    return ledger


class QualificationBatch:
    def __init__(self, root, ledger):
        self.root = Path(root).resolve(strict=True)
        self.raw = _read(self.root / DERIVED, DERIVED_SHA)
        require(self.raw == derive_bytes(self.root), 'CONSENT_CONTEXT_DERIVED_BYTES_CLOSED')
        self.row, execution = links()
        _same([row for row in ledger['assertions'] if is_reference(row)], [self.row], 'CONSENT_CONTEXT_ONE_MAPPED_ASSERTION')
        _same([row for row in ledger['executions'] if is_reference(row)], [execution], 'CONSENT_CONTEXT_ONE_MAPPED_EXECUTION')
        self.claimed = False
        self.closed = False
        self.failure = None

    def _reject(self, error):
        self.failure = self.failure or str(error)
        raise EvidenceFailure(self.failure) from None

    def validate_claim(self, execution, row):
        try:
            require(self.failure is None and not self.claimed and not self.closed, 'CONSENT_CONTEXT_ONE_CLAIM_USE')
            _same(row, self.row, 'CONSENT_CONTEXT_ASSERTION_AND_POINTER')
            _same(execution, document(self.raw), 'CONSENT_CONTEXT_EXACT_EXECUTION_PROOF')
            self.claimed = True
        except EvidenceFailure as error:
            self._reject(error)

    def verify_unchanged(self):
        try:
            require(self.failure is None and self.claimed and not self.closed, 'CONSENT_CONTEXT_FINAL_CLAIM_REQUIRED')
            require(_read(self.root / DERIVED, DERIVED_SHA) == self.raw == derive_bytes(self.root), 'CONSENT_CONTEXT_ALL_BYTES_CLOSED')
            self.closed = True
        except EvidenceFailure as error:
            self._reject(error)
