"""Verify the exact one-assertion Cloud AgeGate admission boundary."""

import copy
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import local_f0_cloud_agegate_immutable_evidence as evidence
from local_f0_cloud_consent_context_evidence import links as consent_context_links
from local_f0_cloud_consent_evidence import links as historical_consent_links


ROOT = Path(__file__).resolve().parents[1]


class AgeGateImmutableEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (ROOT / evidence.DERIVED).read_bytes()
        cls.actual = json.loads(cls.raw)
        cls.row, cls.execution = evidence.links()
        historical_rows, historical_execution = historical_consent_links()
        consent_row, consent_execution = consent_context_links()
        cls.previous = {'assertions': historical_rows + [consent_row],
                        'executions': [historical_execution, consent_execution]}
        cls.previous_bytes = json.dumps(cls.previous).encode('utf8')
        cls.proposed = evidence.propose_ledger_delta(cls.previous_bytes, cls.raw)

    def test_rederives_only_the_adversarial_assertion(self):
        self.assertEqual(evidence.sha(self.raw), evidence.DERIVED_SHA)
        self.assertEqual(evidence.derive_bytes(ROOT), self.raw)
        self.assertEqual(self.proposed['assertions'], self.previous['assertions'] + [self.row])
        self.assertEqual(self.proposed['executions'], self.previous['executions'] + [self.execution])
        self.assertEqual(self.row['assertion_id'], 'vector.AGE-APPEND.adversarial')
        claim, = self.actual['claims']
        self.assertEqual([result['case'] for result in claim['matched_rollback_controls']], evidence.ORDER)
        self.assertEqual(claim['unchanged_business_tables_after_each'], 42)
        self.assertEqual(claim['closed_issuer_grants'], 0)
        self.assertTrue(all(result['diagnostic']['native_gate'] == 'TABLE'
                            and result['diagnostic']['source_position_verified'] is False
                            for result in claim['matched_rollback_controls']))
        batch = evidence.QualificationBatch(ROOT, self.proposed)
        batch.validate_claim(self.actual, self.row)
        batch.verify_unchanged()

    def test_rejects_missing_duplicate_and_aliased_ledger_references(self):
        for change in ('missing_execution', 'duplicate_row', 'wrong_assertion', 'wrong_run'):
            proposal = copy.deepcopy(self.proposed)
            if change == 'missing_execution':
                proposal['executions'].pop()
            elif change == 'duplicate_row':
                proposal['assertions'].append(copy.deepcopy(self.row))
            elif change == 'wrong_assertion':
                proposal['assertions'][-1]['assertion_id'] = 'vector.AGE-APPEND.positive'
            else:
                proposal['executions'][-1]['run_id'] = 'another-run'
            with self.subTest(change=change), self.assertRaises(evidence.EvidenceFailure):
                evidence.QualificationBatch(ROOT, proposal)
        with self.assertRaisesRegex(evidence.EvidenceFailure, 'AGEGATE_IMMUTABLE_NEW_ASSERTION_AND_EXECUTION_ONLY'):
            evidence.propose_ledger_delta(json.dumps(self.proposed).encode('utf8'), self.raw)

    def test_wrong_pointer_and_early_finalization_hold_the_batch(self):
        batch = evidence.QualificationBatch(ROOT, self.proposed)
        with self.assertRaisesRegex(evidence.EvidenceFailure, 'AGEGATE_IMMUTABLE_ASSERTION_AND_POINTER'):
            batch.validate_claim(self.actual, {**self.row, 'json_pointer': '/native_and_ledger'})
        with self.assertRaisesRegex(evidence.EvidenceFailure, 'AGEGATE_IMMUTABLE_ASSERTION_AND_POINTER'):
            batch.validate_claim(self.actual, self.row)

        fresh = evidence.QualificationBatch(ROOT, self.proposed)
        with self.assertRaisesRegex(evidence.EvidenceFailure, 'AGEGATE_IMMUTABLE_FINAL_CLAIM_REQUIRED'):
            fresh.verify_unchanged()
        with self.assertRaisesRegex(evidence.EvidenceFailure, 'AGEGATE_IMMUTABLE_FINAL_CLAIM_REQUIRED'):
            fresh.validate_claim(self.actual, self.row)

    def test_detects_linked_raw_drift_after_claim_and_keeps_failure(self):
        with tempfile.TemporaryDirectory(prefix='agegate-immutable-evidence-test-') as target:
            root = Path(target).resolve(strict=True)
            folder = root / evidence.ASSET
            shutil.copytree(ROOT / evidence.ASSET, folder)
            batch = evidence.QualificationBatch(root, self.proposed)
            batch.validate_claim(self.actual, self.row)
            child_path = folder / evidence.CHILD
            original = child_path.read_bytes()
            raw = json.loads(original)
            raw['results'][2]['diagnostic']['source_position_verified'] = True
            child_path.write_text(json.dumps(raw), encoding='utf8')
            with self.assertRaisesRegex(evidence.EvidenceFailure, 'CONSENT_EVIDENCE_BYTES_DRIFT'):
                batch.verify_unchanged()
            child_path.write_bytes(original)
            with self.assertRaisesRegex(evidence.EvidenceFailure, 'CONSENT_EVIDENCE_BYTES_DRIFT'):
                batch.verify_unchanged()


if __name__ == '__main__':
    unittest.main()
