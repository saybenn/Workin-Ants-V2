"""Check the exact four synthetic Consent denial vectors without a database."""

from copy import deepcopy
import os
from pathlib import Path
import unittest
import uuid

import child
import operation
import prepare
import protocol

SOURCE = Path(os.environ.get("WA_CONSENT_EXACT_SOURCE", prepare.ROOT))
FIXTURE = "13572468-1246-4ad8-9c12-02468ace2468"
EXPECTED_DIAG = ("psql:<stdin>:6: ERROR:  P0001: exact consent binding required\n"
                 "CONTEXT:  PL/pgSQL function platform_private.consent_guard() line 17 at RAISE\n"
                 "LOCATION:  exec_stmt_raise, pl_exec.c:100\n")


def constant(node):
    while type(node).__name__ == "TypeCast":
        node = node.arg
    if type(node).__name__ == "A_Const":
        return None if node.isnull else node.val.sval
    return None


class Vectors(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packet, cls.assets = prepare.assemble(FIXTURE, root=SOURCE)
        cls.parser = prepare.parser()

    def test_expected_vector_case_map_and_pins(self):
        self.assertEqual(self.packet["assertion_id"], "vector.CONSENT-EMPTY.adversarial")
        self.assertEqual(tuple(row["name"] for row in self.packet["cases"]), protocol.CASES)
        self.assertEqual((self.packet["grants_maximum"], len(self.assets)), (12, 25))
        self.assertEqual(set(self.packet["source_asset_sha256"]), set(self.assets))
        self.assertEqual(prepare.assemble(FIXTURE, root=SOURCE), (self.packet, self.assets))
        self.assertEqual(len(prepare.assemble(str(uuid.uuid4()), root=SOURCE)[1]), 25)

    def test_only_expected_proof_factor_differs_by_case(self):
        new_grant_targets = set()
        for case in self.packet["cases"]:
            name = case["name"]
            with self.subTest(name=name):
                expected_factor = protocol.preread_expectation(name)
                self.assertEqual([key for key in set(protocol.MISMATCHES.values()) if expected_factor[key]],
                                 [case["single_guard_factor"]])
                source = self.assets[f"{name}/presentation.sql"]
                presentation = self.parser.parse_sql(source)[0].stmt
                deny = self.parser.parse_sql(self.assets[f"{name}/deny.sql"])
                proof = deny[1].stmt
                cols = ["user_id", "content_revision_id", "action_owner", "action", "context_owner", "context_kind", "context_id"]
                p = {col.name: constant(node) for col, node in
                     zip(presentation.cols, presentation.selectStmt.valuesLists[0], strict=True) if col.name in cols}
                q = {col.name: constant(target.val) for col, target in
                     zip(proof.cols, proof.selectStmt.targetList, strict=True) if col.name in cols}
                difference = {"wrong-action": {"action"}, "wrong-context-kind": {"context_kind"}}.get(name, set())
                self.assertEqual({col for col in cols if p[col] != q[col]}, difference)
                self.assertEqual(q["context_id"], {"null-context": None, "empty-context": ""}.get(name, q["context_id"]))
                self.assertEqual(bool(q["context_id"]), name in ("wrong-action", "wrong-context-kind"))
                self.assertEqual(deny[-1].stmt.kind.name, "TRANS_STMT_ROLLBACK")
                grants = case["grants_in_order"]
                self.assertEqual([len(g["allowed_fields"]) for g in grants], [24, 38, 64])
                self.assertEqual(grants[-1]["action"], "SH-007.v1")
                self.assertEqual({g["database_login_role"] for g in grants}, {"wa_app_runtime"})
                for grant in grants:
                    self.assertNotIn(grant["target_id"], new_grant_targets)
                    new_grant_targets.add(grant["target_id"])

    def test_closed_denial_and_exclusion_bounds(self):
        for name in protocol.CASES:
            before, after = protocol.markers(name)
            self.assertTrue(protocol.denial_receipt(name, 3, [before], False, EXPECTED_DIAG)["exact_source_diagnostic"])
            for wrong in (EXPECTED_DIAG.replace("line 17", "line 4"),
                          EXPECTED_DIAG.replace("P0001", "42501"), EXPECTED_DIAG + "unknown\n"):
                self.assertFalse(protocol.denial_receipt(name, 3, [before], False, wrong)["exact_source_diagnostic"])
            self.assertFalse(protocol.denial_receipt(name, 3, [before, after], False, EXPECTED_DIAG)["exact_source_diagnostic"])
        ids = tuple(str(uuid.uuid4()) for _ in range(12))
        self.assertEqual(len(self.parser.parse_sql(protocol.state_observer_sql(self.assets["full42-state.sql"], ids))), 1)
        for invalid in (ids[:11], ids + ids[:3], ids[:11] + ids[:1]):
            with self.assertRaises(protocol.Held):
                protocol.state_observer_sql(self.assets["full42-state.sql"], invalid)

    def evidence(self):
        before = [{"table": name, "count": 0, "sha256": protocol.sha(b"[]")} for name in self.packet["full42_tables"]]
        seeded = deepcopy(before)
        for row in seeded:
            if row["table"] in ("app.users", "app.user_security_profiles"):
                row.update(count=1, sha256=protocol.sha(row["table"].encode()))
        results, observations, records = [], {}, []
        for i, name in enumerate(protocol.CASES, 1):
            before_marker, _ = protocol.markers(name)
            grant_count = i*3
            results.append({"case": name, "status": "PASS_EXACT_DENIED_ROLLBACK_ONLY",
                            "diagnostic": protocol.denial_receipt(name, 3, [before_marker], False, EXPECTED_DIAG),
                            "single_guard_factor": protocol.MISMATCHES[name], "app_and_issuer_closed": True,
                            "tables_unchanged": 42, "original_triggers_verified": 100,
                            "issued_grants_exact": grant_count, "exact_consent_residue_zero": True,
                            "native_catalog_unchanged": True})
            observations[name] = {"rows": deepcopy(seeded), "excluded_issuer_grant_count": grant_count}
            records.extend((
                {"stage": "preread.sql", "case": name, "exact_acknowledged_observation": True,
                 "consent_owner_committed": False, "observed": protocol.preread_expectation(name)},
                {"stage": "ISSUER_RETENTION", "grants_exact": grant_count, "all_21_columns_verified": True,
                 "observed": {"exact_count": grant_count, "all_immutable_fields_equal": True, "issuer_owned": True,
                              "revoked_false": True, "unexpired": True}},
            ))
        return {"status": child.PASS, "first_failure": None, "complete_final_client_closure": True,
                "evidence_complete": True, "remote_outcome_unconfirmed": False, "posture": "D",
                "assertion_promotions": 0, "results": results, "operations": records,
                "table_observations": {"before_seed": before, "after_seed": seeded, "after_cases": observations}}

    def test_replay_every_native_observation_and_grant(self):
        tables = self.packet["full42_tables"]
        expected = self.evidence()
        self.assertTrue(operation.child_passes(expected, tables))
        early_exit = deepcopy(expected)
        early_exit["results"].pop()
        self.assertFalse(operation.child_passes(early_exit, tables))
        wrong_factor = deepcopy(expected)
        wrong_factor["operations"][4]["observed"]["empty_unregistered_context"] = True
        self.assertFalse(operation.child_passes(wrong_factor, tables))
        drift = deepcopy(expected)
        drift["table_observations"]["after_cases"]["wrong-context-kind"]["rows"][0]["sha256"] = protocol.sha(b"changed")
        self.assertFalse(operation.child_passes(drift, tables))
        lost_grant = deepcopy(expected)
        lost_grant["operations"][-1]["observed"]["exact_count"] -= 1
        self.assertFalse(operation.child_passes(lost_grant, tables))


if __name__ == "__main__":
    unittest.main()
