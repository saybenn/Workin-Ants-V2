"""Source and evidence checks for the finite matching Consent prefix."""

from copy import deepcopy
import os
from pathlib import Path
import unittest
import uuid

import prefix
import run


ROOT = Path(os.environ.get("WA_CONSENT_MATCHING_CHECKOUT", run.ROOT)).resolve()
FIXTURE = "13572468-1246-4ad8-9c12-02468ace2468"


def constant(node):
    while type(node).__name__ == "TypeCast":
        node = node.arg
    if type(node).__name__ == "A_Const":
        return None if node.isnull else node.val.sval
    return None


class MatchingPrefix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = run.predecessor(ROOT)
        cls.protocol = cls.old.protocol
        cls.parser = cls.old.prepare.parser()
        cls.recipe, cls.assets = prefix.assemble(FIXTURE, ROOT, cls.old)

    def test_pins_exact_three_scopes_and_fresh_fixture(self):
        self.assertEqual(prefix.assemble(FIXTURE, ROOT, self.old), (self.recipe, self.assets))
        self.assertEqual(self.recipe["source8_history_sha256"], [self.old.prepare.SHA_INITIAL, self.old.prepare.SHA_APPEND])
        self.assertEqual(self.recipe["related_assertion"], "vector.CONSENT-EMPTY.positive")
        self.assertEqual((self.recipe["assertion_promotions"], self.recipe["runtime"]), (0, "NOT_RUN"))
        grants = self.recipe["grants_in_order"]
        self.assertEqual(len({grant["target_id"] for grant in grants}), 3)
        self.assertEqual([len(grant["allowed_fields"]) for grant in grants], [24, 38, 64])
        self.assertEqual({grant["database_login_role"] for grant in grants}, {"wa_app_runtime"})
        self.assertEqual([grant["action"] for grant in grants],
                         ["publishConsentVersion.v1", "recordConsentPresentation.v1", "SH-007.v1"])
        newer, _ = prefix.assemble(str(uuid.uuid4()), ROOT, self.old)
        self.assertFalse(set(grant["target_id"] for grant in grants) &
                         set(grant["target_id"] for grant in newer["grants_in_order"]))

    def test_matching_context_and_read_only_readback_and_rollback(self):
        def node(leaf):
            statements = self.parser.parse_sql(self.assets[leaf])
            self.assertEqual(len(statements), 1)
            return statements[0].stmt

        common = {"user_id", "content_revision_id", "action_owner", "action", "context_owner", "context_kind", "context_id"}
        presentation = node("presentation.sql")
        proof = node("insert-proof.sql")
        presented = {column.name: constant(value) for column, value in
                     zip(presentation.cols, presentation.selectStmt.valuesLists[0], strict=True) if column.name in common}
        submitted = {column.name: constant(target.val) for column, target in
                     zip(proof.cols, proof.selectStmt.targetList, strict=True) if column.name in common}
        self.assertEqual(presented, submitted)
        self.assertEqual(submitted["action"], "SH-007.v1")
        self.assertTrue(submitted["context_id"])
        self.assertEqual(self.assets["insert-proof.sql"].count("same_transaction"), 1)
        self.assertIn("mutation_transaction_id=pg_current_xact_id()::text", self.assets["read-proof.sql"])
        self.assertEqual(type(node("read-proof.sql")).__name__, "SelectStmt")
        self.assertEqual(node("rollback.sql").kind.name, "TRANS_STMT_ROLLBACK")
        self.assertEqual(prefix.preread_expected(self.old), {
            "exact_prerequisite_rows": 1, "all_other_binding_predicates_exact": True,
            "global_registry_admits": False, "empty_unregistered_context": False,
            "action_mismatch": False, "context_kind_mismatch": False,
        })

    def valid_evidence(self):
        first = [{"table": name, "count": 0, "sha256": self.protocol.sha(b"[]")}
                 for name in self.recipe["full42_tables"]]
        seeded = deepcopy(first)
        for row in seeded:
            if row["table"] in ("app.users", "app.user_security_profiles"):
                row.update(count=1, sha256=self.protocol.sha(row["table"].encode()))
        operations = [{"stage": "SCOPED_GRANT_BIND", "action": grant["action"], "acknowledged": True}
                      for grant in self.recipe["grants_in_order"]]
        for leaf, value in (("preread.sql", prefix.preread_expected(self.old)), ("insert-proof.sql", prefix.OBSERVATION),
                            ("read-proof.sql", prefix.OBSERVATION), ("rollback.sql", {"explicit_rollback_acknowledged": True})):
            operations.append({"stage": leaf, "exact_acknowledged_observation": True, "observed": dict(value)})
        operations.append({"stage": "ISSUER_RETENTION", "grants_exact": 3, "all_21_columns_verified": True,
                           "observed": {"exact_count": 3, "all_immutable_fields_equal": True,
                                        "issuer_owned": True, "revoked_false": True, "unexpired": True}})
        return {"status": prefix.PASS, "first_failure": None, "complete_final_client_closure": True,
                "evidence_complete": True, "remote_outcome_unconfirmed": False, "posture": "D",
                "assertion_promotions": 0, "result": dict(prefix.RESULT), "operations": operations,
                "table_observations": {"before_seed": first, "after_seed": seeded, "after_cases": {
                    prefix.CASE: {"rows": deepcopy(seeded), "excluded_issuer_grant_count": 3}}}}

    def test_closed_scope_rejects_wrong_hash_dirty_state_missing_proof_or_rollback(self):
        complete = self.valid_evidence()
        self.assertTrue(prefix.passes(complete, self.recipe, self.old))
        for leaf in ("insert-proof.sql", "read-proof.sql", "rollback.sql", "ISSUER_RETENTION"):
            missing = deepcopy(complete)
            missing["operations"] = [row for row in missing["operations"] if row["stage"] != leaf]
            with self.subTest(missing=leaf):
                self.assertFalse(prefix.passes(missing, self.recipe, self.old))
        stale = deepcopy(complete)
        row = next(row for row in stale["operations"] if row["stage"] == "read-proof.sql")
        row["observed"]["same_transaction"] = False
        self.assertFalse(prefix.passes(stale, self.recipe, self.old))
        dirty = deepcopy(complete)
        dirty["table_observations"]["after_cases"][prefix.CASE]["rows"][0]["sha256"] = "f" * 64
        self.assertFalse(prefix.passes(dirty, self.recipe, self.old))
        self.assertFalse(prefix.passes({**complete, "assertion_promotions": 1}, self.recipe, self.old))
        self.assertFalse(prefix.passes({**complete, "remote_outcome_unconfirmed": True}, self.recipe, self.old))


if __name__ == "__main__":
    unittest.main()
