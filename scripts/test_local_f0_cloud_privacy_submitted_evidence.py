"""Exercise the closed evidence boundary for one submitted PrivacyRequest INSERT."""

import copy
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import local_f0_cloud_privacy_submitted_evidence as evidence
from local_f0_cloud_agegate_immutable_evidence import links as agegate_links


ROOT = Path(__file__).resolve().parents[1]


class PrivacySubmittedEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (ROOT / evidence.DERIVED).read_bytes()
        cls.actual = json.loads(cls.raw)
        cls.row, cls.execution = evidence.links()
        old_row, old_execution = agegate_links()
        cls.previous = {'assertions': [old_row], 'executions': [old_execution]}
        cls.proposed = evidence.propose_ledger_delta(json.dumps(cls.previous).encode(), cls.raw)

    def test_rederives_one_exact_submitted_insert_and_issuer_only_rollback(self):
        self.assertEqual(evidence.sha(self.raw), evidence.DERIVED_SHA)
        self.assertEqual(evidence.derive_bytes(ROOT), self.raw)
        self.assertEqual(self.proposed['assertions'], self.previous['assertions'] + [self.row])
        self.assertEqual(self.proposed['executions'], self.previous['executions'] + [self.execution])
        claim, = self.actual['claims']
        self.assertEqual((claim['case_id'], claim['assertion_id']), (evidence.CASE, 'positive.wa_app_runtime.insert'))
        self.assertEqual(claim['committed_submitted']['scope']['evidence_count'], 1)
        self.assertEqual(claim['deferred_missing_proof_control']['sqlstate'], 'P0001')
        self.assertEqual(claim['deferred_missing_proof_control']['scope_after']['request_count'], 0)
        self.assertEqual(claim['issuer_grant_columns_compared'], 21)
        self.assertEqual(claim['separate_issuer_grants_exact'], 2)
        batch = evidence.QualificationBatch(ROOT, self.proposed)
        batch.validate_claim(self.actual, self.row)
        batch.verify_unchanged()

    def test_rejects_update_completion_and_multiple_claims_for_this_run(self):
        for asserted in ('positive.wa_app_runtime.update', 'positive.wa_app_runtime.privacy_completion'):
            proposed = copy.deepcopy(self.proposed)
            proposed['assertions'][-1]['assertion_id'] = asserted
            with self.subTest(asserted=asserted), self.assertRaisesRegex(evidence.EvidenceFailure, 'ONE_MAPPED_ASSERTION'):
                evidence.QualificationBatch(ROOT, proposed)
        proposed = copy.deepcopy(self.proposed)
        proposed['assertions'].append({**self.row, 'assertion_id': 'positive.wa_app_runtime.update'})
        with self.assertRaisesRegex(evidence.EvidenceFailure, 'ONE_MAPPED_ASSERTION'):
            evidence.QualificationBatch(ROOT, proposed)
        with self.assertRaisesRegex(evidence.EvidenceFailure, 'NEW_ASSERTION_AND_EXECUTION_ONLY'):
            evidence.propose_ledger_delta(json.dumps(self.proposed).encode(), self.raw)

    def test_rejects_aliased_execution_without_valid_claim(self):
        proposed = copy.deepcopy(self.proposed)
        proposed['executions'][-1]['run_id'] = 'other-run'
        with self.assertRaisesRegex(evidence.EvidenceFailure, 'ONE_MAPPED_EXECUTION'):
            evidence.QualificationBatch(ROOT, proposed)
        batch = evidence.QualificationBatch(ROOT, self.proposed)
        with self.assertRaisesRegex(evidence.EvidenceFailure, 'ASSERTION_AND_POINTER'):
            batch.validate_claim(self.actual, {**self.row, 'json_pointer': '/native_and_ledger'})
        with self.assertRaisesRegex(evidence.EvidenceFailure, 'ASSERTION_AND_POINTER'):
            batch.validate_claim(self.actual, self.row)
        unused = evidence.QualificationBatch(ROOT, self.proposed)
        with self.assertRaisesRegex(evidence.EvidenceFailure, 'FINAL_CLAIM_REQUIRED'):
            unused.verify_unchanged()

    def test_rejects_post_claim_change_to_linked_rollback_readback(self):
        with tempfile.TemporaryDirectory(prefix='privacy-submitted-evidence-test-') as target:
            root = Path(target).resolve(strict=True)
            folder = root / evidence.ASSET
            shutil.copytree(ROOT / evidence.ASSET, folder)
            batch = evidence.QualificationBatch(root, self.proposed)
            batch.validate_claim(self.actual, self.row)
            observed = folder / evidence.OUTER
            raw = observed.read_bytes()
            forged = json.loads(raw)
            forged['privacy_submitted']['table_observations']['rollback']['app.privacy_requests']['count'] += 1
            observed.write_text(json.dumps(forged), encoding='utf8')
            with self.assertRaisesRegex(evidence.EvidenceFailure, 'CONSENT_EVIDENCE_BYTES_DRIFT'):
                batch.verify_unchanged()
            observed.write_bytes(raw)
            with self.assertRaisesRegex(evidence.EvidenceFailure, 'CONSENT_EVIDENCE_BYTES_DRIFT'):
                batch.verify_unchanged()


if __name__ == '__main__':
    unittest.main()
