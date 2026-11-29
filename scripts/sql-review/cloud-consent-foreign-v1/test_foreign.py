"""Check the exact foreign Consent source recipe and evidence offline."""

from copy import deepcopy
import os
from pathlib import Path
import unittest
import uuid

from pglast.stream import RawStream

import foreign_protocol as protocol
import prepare
import prior
import run

SOURCE = Path(os.environ.get("WA_FOREIGN_CONSENT_EXACT_SOURCE", prior.ROOT))
FIXTURE = "13572468-1246-4ad8-9c12-02468ace2468"
STAMP = "2026-11-29T01:23:45.123456Z"


def native_error(name):
    sqlstate, message, statement, routine, line = protocol.expected_diagnostic(name)
    return (f"psql:<stdin>:2: ERROR:  {sqlstate}: {message}\n"
            f"CONTEXT:  PL/pgSQL function {protocol.FUNCTION} line {protocol.CASES[name][1]} at {statement}\n"
            f"LOCATION:  {routine}, pl_exec.c:{line}\n")


class Foreign(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.predecessor = prior.modules(SOURCE)
        cls.recipe, cls.assets = prepare.assemble(FIXTURE, SOURCE, cls.predecessor)
        cls.parse = staticmethod(cls.predecessor.prepare.parser().parse_sql)

    def test_finite_recipe_and_real_alternate_content(self):
        self.assertEqual(len(self.assets), 65)
        self.assertEqual(self.recipe["grants_maximum"], 31)
        self.assertEqual(self.recipe["source8_history_sha256"],
                         [self.predecessor.prepare.SHA_INITIAL, self.predecessor.prepare.SHA_APPEND])
        self.assertEqual(tuple(case["name"] for case in self.recipe["cases"]), tuple(protocol.CASES))
        self.assertEqual(self.recipe["assertion_id"], "control.foreign_consent")
        self.assertEqual(self.recipe["assertion_promotions"], 0)
        self.assertEqual(prepare.assemble(FIXTURE, SOURCE, self.predecessor), (self.recipe, self.assets))
        alternate = self.parse(self.assets["foreign-content/alternate-publisher.sql"])[0].stmt
        p = self.parse(self.assets["foreign-content/presentation.sql"])[0].stmt
        alternate_id = alternate.selectStmt.valuesLists[0][0]
        column = next(i for i, item in enumerate(p.cols) if item.name == "content_revision_id")
        self.assertNotEqual(RawStream()(alternate_id), RawStream()(p.selectStmt.valuesLists[0][column]))
        proof = self.parse(protocol.bind_time(self.assets["foreign-content/deny.sql"], STAMP))[1].stmt
        column = next(i for i, item in enumerate(proof.cols) if item.name == "content_revision_id")
        proof_value = proof.selectStmt.valuesLists[0][column]
        self.assertEqual(RawStream()(alternate_id), RawStream()(proof_value.arg))

    def test_exact_changed_field_or_exact_one_removed_edge(self):
        def fields(statement):
            values = statement.selectStmt.valuesLists[0]
            return {col.name: RawStream()(node.arg if type(node).__name__ == "TypeCast" else node)
                    for col, node in zip(statement.cols, values, strict=True)}
        mapping = {"user_id": "user_id", "content_revision_id": "content_revision_id", "action_owner": "action_owner",
                   "action": "action", "context_owner": "context_owner", "context_kind": "context_kind",
                   "context_id": "context_id", "presentation_hash": "rendered_hash"}
        old = self.predecessor.prepare
        blobs = old.source_inputs(SOURCE)
        run_id = uuid.UUID(FIXTURE)
        for case in self.recipe["cases"]:
            name = case["name"]
            with self.subTest(name=name):
                p = fields(self.parse(self.assets[f"{name}/presentation.sql"])[0].stmt)
                a = fields(self.parse(protocol.bind_time(self.assets[f"{name}/deny.sql"], STAMP))[1].stmt)
                changed = {key for key, field in mapping.items() if a[key] != p[field]}
                self.assertEqual(changed, set() if name in protocol.EDGES else {case["factor"]})
                self.assertEqual(a["context_id"][0], "'")
                stages, grants = case["grant_stages"], case["grants_in_order"]
                self.assertEqual(len(stages), len(grants))
                self.assertEqual(grants[-1]["action"], "SH-007.v1")
                self.assertEqual([g["database_login_role"] for g in grants], ["wa_app_runtime"] * len(grants))
                roots = {model: str(uuid.uuid5(run_id, f"{name}/{model}")) for model, *_ in old.PREFIX}
                base_fields = old.grants(blobs, grants[-1]["principal_user_id"], roots)[-1]["allowed_fields"]
                omitted = case["removed_relationship_token"]
                actual = grants[-1]["allowed_fields"]
                if name in protocol.EDGES:
                    self.assertEqual(len(actual), 63)
                    self.assertEqual([field for field in base_fields if field not in actual], [omitted])
                    self.assertIn(case["factor"], omitted.split("/"))
                    self.assertEqual(protocol.expected_preread(name)["presentation_count"]
                                     + protocol.expected_preread(name)["content_count"], 1)
                else:
                    self.assertIsNone(omitted)
                    self.assertEqual(actual, base_fields)

    def test_missing_read_receipts_reject_generic_or_wrong_statement(self):
        for name, factor in protocol.CASES.items():
            before, after = protocol.markers(name)
            exact = native_error(name)
            ok = protocol.denial_receipt(name, 3, [before], False, exact)
            self.assertEqual(ok["source_body_line"], factor[1])
            for wrong in (exact.replace("pl_exec.c", "execMain.c"), exact.replace("consent_guard", "different_guard"),
                          exact + "DETAIL: irrelevant\n"):
                self.assertIsNone(protocol.denial_receipt(name, 3, [before], False, wrong))
            self.assertIsNone(protocol.denial_receipt(name, 3, [before, after], False, exact))
        for name in protocol.EDGES:
            other = "missing-content-edge" if name == "missing-presentation-edge" else "missing-presentation-edge"
            self.assertIsNone(protocol.denial_receipt(name, 3, [protocol.markers(name)[0]], False, native_error(other)))

    def test_only_a_real_bounded_presentation_timestamp_is_substituted(self):
        path = self.assets["missing-presentation-edge/deny.sql"]
        sql = protocol.bind_time(path, STAMP)
        self.assertIn(f"'{STAMP}'::timestamptz", sql)
        self.assertNotIn(protocol.ACCEPTED_AT, sql)
        for invalid in ("2026-02-31T01:23:45.123456Z", STAMP + "'x", "1", 0, None):
            with self.assertRaises(protocol.Held):
                protocol.bind_time(path, invalid)
        ids = tuple(str(uuid.uuid4()) for _ in range(31))
        self.assertEqual(len(self.parse(protocol.snapshot_sql(self.assets["full42-state.sql"], ids, self.predecessor.protocol))), 1)
        with self.assertRaises(protocol.Held):
            protocol.snapshot_sql(self.assets["full42-state.sql"], ids[:-1], self.predecessor.protocol)

    def modeled_evidence(self):
        before = [{"table": name, "count": 0, "sha256": protocol.sha(b"[]")} for name in self.recipe["full42_tables"]]
        seeded = deepcopy(before)
        for row in seeded:
            if row["table"] in {"app.users", "app.user_security_profiles"}:
                row.update(count=2, sha256=protocol.sha(row["table"].encode()))
        cases, observations, operations = [], {}, []
        for name, count in zip(protocol.CASES, protocol.COUNTS[1:], strict=True):
            before_marker, _ = protocol.markers(name)
            clauses = protocol.denial_receipt(name, 3, [before_marker], False, native_error(name))
            cases.append({
                "case": name, "factor": protocol.CASES[name][0], "status": "PASS_EXACT_DENIED_ROLLBACK_ONLY",
                "diagnostic": clauses, "anchor": {"count": 1, "full_binding_exact": True, "presented_at": STAMP},
                "preread": protocol.expected_preread(name), "alternate_content_present": name == "foreign-content",
                "omitted_relation_only": name in protocol.EDGES, "bound_time_verified": True,
                "app_and_issuer_closed": True, "tables_unchanged": 42, "original_triggers_verified": 100,
                "issued_grants_exact": count, "exact_case_residue_zero": True, "native_catalog_unchanged": True,
            })
            observations[name] = {"rows": deepcopy(seeded), "excluded_issuer_grant_count": count}
            operations.append({"stage": "ISSUER_RETENTION", "case": name, "grants_exact": count,
                               "all_21_columns_verified": True, "observed": protocol.retention_expected(count)})
        return {"status": protocol.PASS, "first_failure": None, "complete_final_client_closure": True,
                "evidence_complete": True, "remote_outcome_unconfirmed": False, "posture": "D",
                "assertion_promotions": 0, "results": cases, "operations": operations,
                "table_observations": {"before_seed": before, "after_seed": seeded, "after_cases": observations}}

    def test_machine_pass_needs_each_hidden_read_and_exact_postchecks(self):
        evidence = self.modeled_evidence()
        validate = self.predecessor.protocol
        self.assertTrue(protocol.passes(evidence, self.recipe, validate))
        dropped = deepcopy(evidence)
        dropped["results"].pop()
        wrong_frame = deepcopy(evidence)
        wrong_frame["results"][-1]["diagnostic"]["source_body_line"] = 6
        missing_probe = deepcopy(evidence)
        missing_probe["results"][-1]["preread"]["presentation_count"] = 0
        grant = deepcopy(evidence)
        grant["operations"][-1]["observed"]["exact_count"] = 30
        altered = deepcopy(evidence)
        altered["table_observations"]["after_cases"]["foreign-content"]["rows"][3]["sha256"] = protocol.sha(b"changed")
        for invalid in (dropped, wrong_frame, missing_probe, grant, altered):
            self.assertFalse(protocol.passes(invalid, self.recipe, validate))
        self.assertEqual(run.owner_type((self.predecessor, *self.predecessor.operation.mechanism())).__name__, "Owner")


if __name__ == "__main__":
    unittest.main()
