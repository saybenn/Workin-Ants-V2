"""Exercise the exact four-case Consent evidence admission boundary."""

import copy
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import local_f0_cloud_consent_context_evidence as evidence
from local_f0_cloud_consent_evidence import links as historical_consent_links


ROOT = Path(__file__).resolve().parents[1]


class ConsentContextEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (ROOT / evidence.DERIVED).read_bytes()
        cls.context = json.loads(cls.raw)
        cls.row, cls.execution = evidence.links()
        historical_rows, historical_execution = historical_consent_links()
        cls.previous = {'assertions': historical_rows, 'executions': [historical_execution]}
        cls.proposed = evidence.propose_ledger_delta(json.dumps(cls.previous).encode(), cls.raw)

    def test_rederives_only_adversarial_claim_and_preserves_historical_claim(self):
        self.assertEqual(hashlib.sha256(self.raw).hexdigest(), evidence.DERIVED_SHA)
        self.assertEqual(evidence.derive_bytes(ROOT), self.raw)
        self.assertEqual(self.proposed['assertions'][:-1], self.previous['assertions'])
        self.assertEqual(self.proposed['executions'][:-1], self.previous['executions'])
        self.assertEqual(self.proposed['assertions'][-1]['assertion_id'], 'vector.CONSENT-EMPTY.adversarial')
        batch = evidence.QualificationBatch(ROOT, self.proposed)
        batch.validate_claim(self.context, self.row)
        batch.verify_unchanged()

    def test_rejects_missing_or_aliased_and_duplicate_ledger_references(self):
        for change in ('missing_execution', 'duplicate_row', 'wrong_assertion'):
            proposal = copy.deepcopy(self.proposed)
            if change == 'missing_execution':
                proposal['executions'].pop()
            elif change == 'duplicate_row':
                proposal['assertions'].append(copy.deepcopy(self.row))
            else:
                proposal['assertions'][-1]['assertion_id'] = 'control.empty_context'
            with self.subTest(change=change), self.assertRaises(evidence.EvidenceFailure):
                evidence.QualificationBatch(ROOT, proposal)

    def test_redirection_and_early_finalization_leave_batch_held(self):
        batch = evidence.QualificationBatch(ROOT, self.proposed)
        with self.assertRaisesRegex(evidence.EvidenceFailure, 'CONSENT_CONTEXT_ASSERTION_AND_POINTER'):
            batch.validate_claim(self.context, {**self.row, 'json_pointer': '/native_and_ledger'})
        with self.assertRaisesRegex(evidence.EvidenceFailure, 'CONSENT_CONTEXT_ASSERTION_AND_POINTER'):
            batch.validate_claim(self.context, self.row)

        fresh = evidence.QualificationBatch(ROOT, self.proposed)
        with self.assertRaisesRegex(evidence.EvidenceFailure, 'CONSENT_CONTEXT_FINAL_CLAIM_REQUIRED'):
            fresh.verify_unchanged()
        with self.assertRaisesRegex(evidence.EvidenceFailure, 'CONSENT_CONTEXT_FINAL_CLAIM_REQUIRED'):
            fresh.validate_claim(self.context, self.row)

    def test_rejects_tampering_with_a_referenced_raw_result(self):
        with tempfile.TemporaryDirectory(prefix='consent-context-evidence-test-') as target:
            root = Path(target).resolve(strict=True)
            folder = root / evidence.ASSET
            shutil.copytree(ROOT / evidence.ASSET, folder)
            child_path = folder / evidence.CHILD
            raw = json.loads(child_path.read_bytes())
            raw['results'][2]['diagnostic']['sqlstate'] = '42501'
            child_path.write_text(json.dumps(raw), encoding='utf8')
            with self.assertRaisesRegex(evidence.EvidenceFailure, 'CONSENT_EVIDENCE_BYTES_DRIFT'):
                evidence.derive_bytes(root)


if __name__ == '__main__':
    unittest.main()
