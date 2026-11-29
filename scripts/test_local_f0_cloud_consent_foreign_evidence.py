"""Exercise the exact archive, single claim, and merge-safe ledger append."""

import copy
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import local_f0_cloud_consent_foreign_evidence as evidence


ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / 'context/reconciliation/local-f0-assertion-evidence.json'


class ForeignConsentEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (ROOT / evidence.DERIVED).read_bytes()
        cls.actual = json.loads(cls.raw)
        cls.row, cls.execution = evidence.links()
        cls.ledger = json.loads(LEDGER.read_bytes())
        cls.prior = {**cls.ledger, 'assertions': [row for row in cls.ledger['assertions'] if not evidence.is_reference(row)],
                     'executions': [run for run in cls.ledger['executions'] if not evidence.is_reference(run)]}

    def test_rederives_the_one_claim_from_the_exact_archive(self):
        self.assertEqual(evidence.sha(self.raw), evidence.DERIVED_SHA)
        self.assertEqual(evidence.derive_bytes(ROOT), self.raw)
        claim, = self.actual['claims']
        self.assertEqual(claim['assertion_id'], 'control.foreign_consent')
        self.assertEqual(claim['closed_issuer_grants'], 31)
        hidden = claim['matched_rollback_controls'][-2:]
        self.assertEqual([(row['diagnostic']['sqlstate'], row['diagnostic']['source_body_line']) for row in hidden],
                         [('P0002', 6), ('P0002', 7)])
        batch = evidence.QualificationBatch(ROOT, self.ledger)
        batch.validate_claim(self.actual, self.row)
        batch.verify_unchanged()

    def test_appends_one_assertion_and_execution_after_existing_entries(self):
        proposed = evidence.propose_ledger_delta(json.dumps(self.prior).encode('utf8'), self.raw)
        self.assertEqual(proposed['assertions'], self.prior['assertions'] + [self.row])
        self.assertEqual(proposed['executions'], self.prior['executions'] + [self.execution])
        self.assertEqual({k: v for k, v in proposed.items() if k not in ('assertions', 'executions')},
                         {k: v for k, v in self.prior.items() if k not in ('assertions', 'executions')})
        with self.assertRaisesRegex(evidence.EvidenceFailure, 'FOREIGN_CONSENT_NEW_ASSERTION_AND_EXECUTION_ONLY'):
            evidence.propose_ledger_delta(json.dumps(proposed).encode('utf8'), self.raw)

    def test_unexpected_claim_ledger_reference_and_pointer_hold(self):
        for change in ('duplicate', 'wrong_assertion', 'missing_execution'):
            ledger = copy.deepcopy(self.ledger)
            if change == 'duplicate':
                ledger['assertions'].append(copy.deepcopy(self.row))
            elif change == 'wrong_assertion':
                next(row for row in ledger['assertions'] if evidence.is_reference(row))['assertion_id'] = 'control.consent_chain'
            else:
                ledger['executions'] = [row for row in ledger['executions'] if not evidence.is_reference(row)]
            with self.subTest(change=change), self.assertRaises(evidence.EvidenceFailure):
                evidence.QualificationBatch(ROOT, ledger)
        batch = evidence.QualificationBatch(ROOT, self.ledger)
        with self.assertRaisesRegex(evidence.EvidenceFailure, 'FOREIGN_CONSENT_ASSERTION_AND_POINTER'):
            batch.validate_claim(self.actual, {**self.row, 'json_pointer': '/native_and_ledger'})
        with self.assertRaisesRegex(evidence.EvidenceFailure, 'FOREIGN_CONSENT_ASSERTION_AND_POINTER'):
            batch.validate_claim(self.actual, self.row)

    def test_rejects_postclaim_drift_in_an_exact_guard_frame(self):
        with tempfile.TemporaryDirectory(prefix='consent-foreign-evidence-test-') as scratch:
            root = Path(scratch).resolve(strict=True)
            folder = root / evidence.ASSET
            shutil.copytree(ROOT / evidence.ASSET, folder)
            batch = evidence.QualificationBatch(root, self.ledger)
            batch.validate_claim(self.actual, self.row)
            path = folder / evidence.CHILD
            raw = json.loads(path.read_bytes())
            raw['results'][-1]['diagnostic']['source_body_line'] = 6
            path.write_text(json.dumps(raw), encoding='utf8')
            with self.assertRaisesRegex(evidence.EvidenceFailure, 'CONSENT_EVIDENCE_BYTES_DRIFT'):
                batch.verify_unchanged()


if __name__ == '__main__':
    unittest.main()
