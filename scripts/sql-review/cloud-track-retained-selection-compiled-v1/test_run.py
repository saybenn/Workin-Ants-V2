"""Offline checks for the exact retained fixture and compiled response boundary."""

from copy import deepcopy
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import run


class RetainedProofTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.material = run.proof.load()
        cls.cases = run.proof.unique_json(run.fixture(cls.material))['cases']

    def test_exact_restricted_fixtures(self):
        self.assertEqual(tuple(self.cases), run.proof.CASES)
        for index, (name, case) in enumerate(self.cases.items()):
            input_value = case['input']
            prior = self.material[0]['cases'][name]
            self.assertEqual(case['context']['allowedFields'], prior['grants']['retained-effect']['allowed_fields'])
            self.assertEqual(input_value['lease']['workId'], prior['ids']['work'])
            self.assertEqual(input_value['selection']['id'], prior['ids']['selection'])
            self.assertEqual(input_value['selection']['billingModel'], ('free', 'subscription')[index])
            self.assertEqual(input_value['selection']['provider'], ('none', 'manual')[index])
            self.assertEqual(input_value['source']['outboxId'], prior['source_ids']['free'])
            self.assertEqual(input_value['rows']['enrollment'], prior['ids']['enrollment'])

    def test_child_response_binds_case_clock_result_and_two_transactions(self):
        case = run.proof.CASES[0]
        receipt = self.cases[case]['input']['rows']['enrollment']
        clock = {'server_ms': 1795931100000, 'lease_ms': 1795931220000}
        expected = {'schema': run.runtime.SCHEMA, 'case': case, 'phase': 'REPLAY', 'status': 'PASS',
                    'outcome': 'replay', 'lease': {'fence': '1', 'expiresAtMs': clock['lease_ms']},
                    'grant_expires_at_ms': clock['server_ms'] + 120000, 'pools_closed': True,
                    'runtime': {'pid': 830, 'xid': '120', 'terminal': 'commit'},
                    'issuer': {'pid': 831, 'xid': '121', 'terminal': 'commit',
                               'grant_id': 'f35832c0-35fa-4eaa-a0fb-bb87eeebec47'},
                    'result': {'outcome': 'already_enrolled', 'selectionRevision': '0', 'receipt': receipt}}

        def read(value, protected=()):
            result = SimpleNamespace(stdout=run.proof.canonical(value), stderr=b'', returncode=0)
            return run.runtime.read_node(result, case, 'REPLAY', clock, receipt, protected)

        self.assertEqual(read(expected), expected)
        wrong_phase = {**expected, 'phase': 'COMMIT'}
        wrong_xid = deepcopy(expected)
        wrong_xid['issuer']['xid'] = expected['runtime']['xid']
        wrong_result = deepcopy(expected)
        wrong_result['result']['outcome'] = 'enrolled'
        for bad in (wrong_phase, wrong_xid, wrong_result, {**expected, 'pools_closed': False}):
            with self.subTest(bad=bad), self.assertRaises(run.proof.Held):
                read(bad)
        with self.assertRaises(run.proof.Held):
            read(expected, (receipt,))

    def test_unapproved_operation_refuses_before_reading_the_packet(self):
        with self.assertRaisesRegex(run.proof.Held, 'TRACK_COMPILED_EXPLICIT_OPERATION_REQUIRED'):
            run.execute(None, approved=False)

    def test_owner_configuration_extends_the_inherited_immutable_registries(self):
        class Original:
            def configure_program(self):
                self.program = SimpleNamespace(SAFE_FAILURE_STAGES=frozenset({'INHERITED_STAGE'}),
                                               SAFE_FAILURE_CODES=frozenset({'INHERITED_FAILURE'}))
                self.report = {'limits': {}}

        track = SimpleNamespace(owner_type=lambda *args: Original)
        owner = run.owner_type(track, None, None, None, self.material, {})()
        path = run.HERE / 'retained_runtime.py'
        owner.blobs = {path.relative_to(run.ROOT).as_posix(): path.read_bytes()}
        with patch.object(run.previous, 'scoped_codes', return_value={'INHERITED_BUSINESS_FAILURE'}):
            owner.configure_program()
        self.assertTrue({'INHERITED_STAGE', run.runtime.STAGE} <= owner.program.SAFE_FAILURE_STAGES)
        self.assertTrue({'INHERITED_FAILURE', 'INHERITED_BUSINESS_FAILURE', 'TRACK_COMPILED_TERMINAL_RECEIPT'}
                        <= owner.program.SAFE_FAILURE_CODES)

    def test_unconfirmed_commit_latches_uncertainty_before_any_followup_sql(self):
        case = run.proof.CASES[0]
        lease = 'a' * 64
        stop = {'schema': run.runtime.SCHEMA, 'case': case, 'phase': 'COMMIT', 'status': 'STOPPED',
                'pools_closed': True, 'code': 'OUTCOME_UNCONFIRMED', 'app_status': 'unconfirmed',
                'outcome_unconfirmed': True}

        class Original:
            def __init__(self):
                self.leases = {case: lease}

            def identity(self):
                return None

            def global_closure(self):
                raise AssertionError('unexpected SQL after commit uncertainty')

        owner = SimpleNamespace(business_spec=self.material[0], resources=SimpleNamespace(cid='1' * 64),
                                name='only-test-target', transport=SimpleNamespace(unknown=False),
                                docker=SimpleNamespace(remote_unknown=False), report={'compiled_track': {'invocations': {}}},
                                exact_container_exec=lambda *args, **kwargs: SimpleNamespace(
                                    stdout=run.proof.canonical(stop), stderr=b'', returncode=1))
        reads = []

        def save():
            reads.append((owner.transport.unknown, owner.docker.remote_unknown))
            return True

        owner.program = SimpleNamespace(passwords={owner.name: {'wa_worker': 'b' * 64, 'wa_context_issuer': 'c' * 64}},
                                        all_secrets=[lease, 'b' * 64, 'c' * 64], best_effort_save=save)
        clock = {'server_ms': 1795931100000, 'lease_ms': 1795931220000}
        scope = run.runtime.coordinator(owner, Original())
        with patch.object(run.runtime, 'live_clock', return_value=clock):
            with self.assertRaisesRegex(run.proof.Held, 'TRACK_COMPILED_CHILD_STOPPED'):
                scope.retained(case, lease, 'COMMIT', {})
        self.assertEqual(reads, [(False, False), (True, True)])
        self.assertEqual(owner.report['compiled_track']['invocations'][case + '-commit']['node'], stop)


if __name__ == '__main__':
    unittest.main()
