import json
from pathlib import Path
import unittest
from unittest.mock import Mock

import pglast

import operation
import prepare_submitted_only as recipe
import proof


GRANT_COLUMNS = (
    'id', 'token_hash', 'issuer_service', 'principal_user_id', 'service_principal', 'database_login_role',
    'owner_module_id', 'action', 'purpose', 'target_kind', 'target_id', 'allowed_fields', 'policy_version',
    'security_generation', 'source_generation', 'backend_pid', 'transaction_id', 'expires_at', 'revoked_at',
    'created_at', 'mutation_transaction_id',
)


class TestIssuerRetention(unittest.TestCase):
    def setUp(self):
        self.instances = {}
        for index in (1, 2):
            identifier = f'00000000-0000-4000-8000-{index:012d}'
            values = {name: f"'case-{index}-{name}'" for name in GRANT_COLUMNS}
            values['id'] = f"'{identifier}'::uuid"
            self.instances[index] = {'id': identifier, 'values': values}
        self.observed = {'exact_count': 1, 'all_immutable_fields_equal': True, 'issuer_owned': True,
                         'revoked_false': True, 'unexpired': True}

    def test_reads_exact_fields_for_one_and_two_grants(self):
        for count in (1, 2):
            with self.subTest(count=count):
                instances = {index: self.instances[index] for index in range(1, count + 1)}
                observed = {**self.observed, 'exact_count': count}
                read = Mock(return_value=json.dumps(observed))
                ids, actual = proof.retain_issuer_grants(instances, GRANT_COLUMNS, count, read, json.loads)
                self.assertEqual(ids, tuple(value['id'] for value in instances.values()))
                self.assertEqual(actual, observed)
                read.assert_called_once()
                role, query = read.call_args.args
                self.assertEqual(role, 'wa_context_issuer')
                statements = pglast.parse_sql(query)
                self.assertEqual(len(statements), 1)
                self.assertIsInstance(statements[0].stmt, pglast.ast.SelectStmt)
                self.assertEqual(query.count(' UNION ALL '), count - 1)
                self.assertEqual(query.count(' IS NOT DISTINCT FROM '), 21 * count)
                for instance in instances.values():
                    values = instance['values']
                    self.assertIn(f"FROM platform.database_action_grant g WHERE g.id={values['id']}", query)
                    for name, value in values.items():
                        self.assertIn(f'g.{name} IS NOT DISTINCT FROM ({value})', query)
                self.assertEqual(query.count('g.issuer_service=session_user::text AS issuer_owned'), count)
                self.assertEqual(query.count('g.revoked_at IS NULL AS revoked_false'), count)
                self.assertEqual(query.count('g.expires_at>clock_timestamp() AS unexpired'), count)

    def test_rejects_inexact_issuer_readback(self):
        instances = {1: self.instances[1]}
        for wrong in ({'exact_count': 2}, {'exact_count': True}, {'exact_count': 1.0},
                      {'all_immutable_fields_equal': False}, {'issuer_owned': False},
                      {'revoked_false': False}, {'unexpired': False}, {'unexpected': True}):
            with self.subTest(wrong=wrong):
                read = Mock(return_value=json.dumps({**self.observed, **wrong}))
                with self.assertRaisesRegex(ValueError, proof.RETENTION_UNCONFIRMED):
                    proof.retain_issuer_grants(instances, GRANT_COLUMNS, 1, read, json.loads)
                read.assert_called_once()

    def test_rejects_nonprivacy_counts_and_repeated_grants_before_read(self):
        read = Mock()
        for instances, count in (({}, 0), (self.instances, 3), ({1: self.instances[1], 2: self.instances[1]}, 2)):
            with self.subTest(count=count), self.assertRaisesRegex(ValueError, proof.RETENTION_UNCONFIRMED):
                proof.retain_issuer_grants(instances, GRANT_COLUMNS, count, read, json.loads)
        read.assert_not_called()


class TestSubmittedScope(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads((Path(__file__).parent / operation.MANIFEST).read_bytes())

    def test_both_exact_case_sources(self):
        for leaf, positive in zip(proof.ORDER, (True, False), strict=True):
            case = self.manifest['cases'][leaf]
            actual = (Path(__file__).parent / 'draft' / leaf).read_text()
            self.assertEqual(actual, recipe.transaction_body(case, positive))
            self.assertEqual(recipe.sha(actual.encode()), case['sql_sha256'])
            self.assertEqual(len(case['grant']['allowed_fields']), 85)
            self.assertNotIn('UPDATE/', '\n'.join(case['grant']['allowed_fields']))
            self.assertEqual(len(pglast.parse_sql(proof.scope_sql(case))), 1)

    def test_receipt_comparator_folds_no_other_fields(self):
        self.assertEqual(proof.expected_scope(None), {'request_count': 0, 'command_count': 0, 'evidence_count': 0,
                                                     'xid': None, 'source_exact': False, 'command_exact': False,
                                                     'evidence_exact': False})
        self.assertEqual(proof.expected_scope('123', evidence=True)['evidence_count'], 1)
        self.assertEqual(proof.expected_scope('123')['evidence_count'], 0)

    def test_only_observed_deltas_are_accepted(self):
        keys = proof.WRITE_TABLES | proof.SEED_TABLES | {proof.GRANTS}
        keys |= {f'other.{i}' for i in range(42 - len(keys))}
        before = {name: {'count': 0, 'rows_sha256': 'a' * 64} for name in keys}
        expected = dict.fromkeys(proof.WRITE_TABLES | {proof.GRANTS}, 1)
        new = {name: dict(row) if name not in expected else {'count': 1, 'rows_sha256': 'b' * 64}
               for name, row in before.items()}
        self.assertTrue(proof.state_difference(before, new, expected))
        self.assertFalse(proof.state_difference(before, new, {proof.GRANTS: 1}))
        new['other.1']['rows_sha256'] = 'f' * 64
        self.assertFalse(proof.state_difference(before, new, expected))

    def test_guard_refusal_observation_bound_to_function_and_line(self):
        exact = ('psql:<stdin>:5: ERROR: P0001: missing exact atomic owner proof for PrivacyRequest\n'
                 'CONTEXT:  PL/pgSQL function platform_private.commit_privacyrequest() line 15 at RAISE\n'
                 'LOCATION:  exec_stmt_raise, pl_exec.c:3911\n')
        self.assertTrue(proof.diagnostic(exact, 15))
        self.assertFalse(proof.diagnostic(exact, 16))
        self.assertFalse(proof.diagnostic(exact.replace('P0001', '42501'), 15))
        self.assertFalse(proof.diagnostic(exact + 'additional row\n', 15))

    def test_draft_root_cannot_admit_execution(self):
        with self.assertRaisesRegex(ValueError, 'PRIVACY_SUBMITTED_DRAFT_ROOT'):
            operation.root_path(Path('/workspace/Workin-Ants-Phase0-cloud'), False)
        self.assertIsNotNone(operation.EXECUTE_FLAG)


if __name__ == '__main__':
    unittest.main()
