"""Exercise the exact AgeGate fixture, native ACL and evidence protocol offline."""

from copy import deepcopy
import os
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import agegate_child as child
import agegate_protocol as protocol
import prepare
import run

SOURCE = Path(os.environ.get("WA_AGEGATE_EXACT_SOURCE", prepare.ROOT))


def native_error(table, *, context=""):
    return f"psql:<stdin>:8: ERROR:  42501: permission denied for table {table.split('.')[-1]}\n" \
        + context + "LOCATION:  aclcheck_error, aclchk.c:2841\n"


class AgeGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recipe, cls.assets = prepare.assemble(SOURCE)
        cls.prior, cls.modules = run.mechanism(SOURCE)
        cls.parse_diag = staticmethod(protocol.native_parser((SOURCE / prepare.NATIVE_PARSER).read_bytes()))

    def test_fixed_fixture_projection_and_source8_compatible_composition(self):
        seed = self.assets["fixture-seed.sql"]
        original = set((SOURCE / prepare.FIXTURE).read_text().splitlines())
        self.assertEqual(len(seed.splitlines()), 15)
        self.assertTrue(set(seed.splitlines()) <= original)
        self.assertEqual(seed.count("owner_commit;"), 8)
        self.assertNotIn("physical_guard", seed)
        for row, (table, verb) in zip(self.recipe["cases"], prepare.CASES.values(), strict=True):
            self.assertEqual((row["table"], row["verb"], row["login"]), (table, verb, prepare.APP))
        self.assertEqual((self.recipe["posture"], self.recipe["assertion_promotions"], self.recipe["issuer_grants"]), ("D", 0, 0))
        self.assertEqual(len(self.assets), 12)
        self.assertIsNotNone(run.owner_type((self.prior, *self.modules)))

    def test_native_error_is_precise_for_each_role_and_table_operation(self):
        for name, (table, _) in prepare.CASES.items():
            before, after = prepare.markers(name)
            sql = self.assets[f"{name}/deny.sql"]
            acl = prepare.EXPECTED_ACL
            error = native_error(table)
            self.assertEqual(protocol.guard_receipt(name, self.parse_diag, sql, acl, 3, [before], False, error)["native_object"], table)
            for bad in (error.replace("42501", "P0001"), error.replace(table.split(".")[-1], "different_table"),
                        error.replace("aclcheck_error, aclchk.c", "exec_stmt_raise, pl_exec.c"),
                        error + "DETAIL arbitrary\n"):
                self.assertIsNone(protocol.guard_receipt(name, self.parse_diag, sql, acl, 3, [before], False, bad))
            self.assertIsNone(protocol.guard_receipt(name, self.parse_diag, sql, acl, 3, [before, after], False, error))
            self.assertIsNone(protocol.guard_receipt(name, self.parse_diag, sql, {**acl, "update_any_column": True},
                                                     3, [before], False, error))

    def test_optional_native_position_matches_only_the_exact_dml(self):
        name = "block-extension"
        before, _ = prepare.markers(name)
        sql = self.assets[f"{name}/deny.sql"]
        line = sql.splitlines()[1][:60] + "..."
        position = f"LINE 1: {line}\n        ^\n"
        source = "app.age_gate_blocks"
        accepted = protocol.guard_receipt(name, self.parse_diag, sql, prepare.EXPECTED_ACL, 3, [before],
                                          False, native_error(source, context=position))
        self.assertIs(accepted["source_position_verified"], True)
        rejected = protocol.guard_receipt(name, self.parse_diag, sql, prepare.EXPECTED_ACL, 3, [before], False,
                                          native_error(source, context=f"LINE 1: {sql.splitlines()[0]}\n        ^\n"))
        self.assertIsNone(rejected)

    def modeled_evidence(self):
        base = [{"table": table, "count": 0, "sha256": protocol.EMPTY} for table in self.recipe["full42_tables"]]
        seeded = deepcopy(base)
        for row in seeded:
            if row["table"] in prepare.FIXTURE_TABLES:
                row.update(count=1, sha256=prepare.sha(row["table"].encode()))
        fixture = {**dict.fromkeys(prepare.FIXTURE_FLAGS, True),
                   **{key: prepare.sha(key.encode()) for key in prepare.FINGERPRINTS}}
        retained = {"full42": seeded, "fixture": fixture}
        results = []
        for name, (table, verb) in prepare.CASES.items():
            before, _ = prepare.markers(name)
            sql = self.assets[f"{name}/deny.sql"]
            diag = protocol.guard_receipt(name, self.parse_diag, sql, prepare.EXPECTED_ACL, 3, [before], False, native_error(table))
            results.append({"case": name, "verb": verb, "status": "PASS_EXACT_APP_TABLE_ACL_ROLLBACK",
                            "acl": dict(prepare.EXPECTED_ACL), "diagnostic": diag, "same_app_tuple": True,
                            "app_backend_absent": True, "all_other_clients_absent": True,
                            "native_catalog_unchanged": True, "all_100_triggers_restored": True,
                            "after": deepcopy(retained)})
        return {"status": protocol.PASS, "first_failure": None, "complete_final_client_closure": True,
                "evidence_complete": True, "remote_outcome_unconfirmed": False, "posture": "D",
                "assertion_promotions": 0, "unborn": base, "seeded": retained, "results": results,
                "readbacks": {name: deepcopy(retained) for name in prepare.CASES}}

    def test_independent_evidence_refuses_missing_case_residue_and_grant(self):
        expected = self.modeled_evidence()
        self.assertTrue(protocol.child_passes(expected, self.recipe))
        early_exit = deepcopy(expected)
        early_exit["results"].pop()
        grant = deepcopy(expected)
        row = next(item for item in grant["readbacks"]["block-delete"]["full42"] if item["table"] == "platform.database_action_grant")
        row.update(count=1, sha256=prepare.sha(b"unexpected grant"))
        state = deepcopy(expected)
        state["results"][-1]["after"]["fixture"]["block_sha256"] = prepare.sha(b"rewritten block")
        unclosed = deepcopy(expected)
        unclosed["results"][-1]["app_backend_absent"] = False
        for invalid in (early_exit, grant, state, unclosed):
            self.assertFalse(protocol.child_passes(invalid, self.recipe))

    def test_mock_coordinator_never_opens_issuer_and_stops_after_first_bad_diagnostic(self):
        fixture = self.modeled_evidence()
        assets = self.assets
        original = self.prior.child
        native = {"catalog": "reviewed source8"}
        roles = original.ROLES

        class Session:
            def __init__(self, role, coordinator):
                self.closed = False
                self.process = SimpleNamespace(poll=lambda: self.exit)
                self.exit = None
                self.owner = coordinator.owner
                self.owner.logins.append(role)

            def begin(self, level):
                assert level == "read committed"

            def capture(self):
                return ("app", "same backend", "same transaction")

            def call(self, sql):
                assert self.exit is None
                case = self.owner.report["agegate_immutable"]["child_trace"]["current_case"]
                if sql == assets[f"{case}/acl.sql"]:
                    return [prepare.canonical(prepare.EXPECTED_ACL).decode()], True, ""
                assert sql == assets[f"{case}/deny.sql"]
                self.exit = 3
                diagnostic = native_error(prepare.CASES[case][0])
                if case == self.owner.fail_case:
                    diagnostic = diagnostic.replace("aclcheck_error", "irrelevant_routine")
                return [prepare.markers(case)[0]], False, diagnostic

            def close(self):
                self.closed = True
                self.owner.closures += 1
                return self.exit if self.exit is not None else 0

        class Cloud:
            def raw(self, role, sql):
                assert role == "postgres"
                ok = fixture["seeded"] if self.owner.has_seed else {"full42": fixture["unborn"]}
                values = {
                    prepare.GLOBAL_CLIENTS: "0",
                    assets["trigger-observer.sql"]: prepare.canonical(original.protocol.TRIGGERS).decode(),
                    assets["full42-state.sql"]: prepare.canonical(ok["full42"]).decode(),
                    self.owner.blobs[prepare.NATIVE_COLLECTOR].decode(): prepare.canonical(native).decode(),
                }
                if self.owner.has_seed:
                    values[assets["fixture-scope.sql"]] = prepare.canonical(ok["fixture"]).decode()
                return values[sql]

        class Context:
            def record(self, record):
                self.evidence.value["operations"].append(record)
                self.evidence.save()

            def commit(self, role, sql, _):
                assert role == "postgres" and sql == assets["fixture-seed.sql"] and not self.owner.has_seed
                self.owner.has_seed = True

        support = (SimpleNamespace(BoundedSession=Session), {
            "CloudContext": Cloud, "CLOSED_ERRORS": set(),
            "render_context": lambda *_: {"Session": object, "Coordinator": Context, "quote": repr},
        })
        for fail_case, expected in ((None, 4), ("attempt-delete", 1)):
            with self.subTest(fail_case=fail_case), patch.object(original, "supports", return_value=support):
                cid, born = "b" * 64, "2026-11-29T00:00:00Z"
                program = SimpleNamespace(all_secrets=[], digest=lambda x: prepare.sha(prepare.canonical(x)),
                                          save=lambda: None, record_failure=lambda *_: None,
                                          write_safe=lambda leaf, _: {"path": "noop-" + leaf})
                owner = SimpleNamespace(
                    report={"agegate_immutable": {}, "authentication": [
                        {"role": role, "correct_password": "PASS_SCRAM", "wrong_password": "PASS_REJECTED",
                         "actual_connection_closed": True} for role in roles],
                            "auth_comparisons": [{"role": role, "checks": {"applies": True}} for role in roles]},
                    operation={"source": {"commit": "a"*40, "tree": "b"*40}, "run_id": "mock"},
                    transport=SimpleNamespace(unknown=False), docker=SimpleNamespace(remote_unknown=False),
                    program=program, raw=b"mock operation", resources=SimpleNamespace(cid=cid, volume_birth=born),
                    observed_target=lambda: {"container_id": cid, "volume_created_at": born},
                    blobs=prepare.checked(SOURCE, prepare.PINS), logins=[], closures=0, has_seed=False, fail_case=fail_case,
                )
                _, outcome = child.coordinate(owner, native, self.recipe, assets, self.prior)
                self.assertEqual(len(outcome["results"]), expected)
                self.assertEqual(owner.logins, [prepare.APP] * (expected + int(bool(fail_case))))
                self.assertEqual(owner.closures, len(owner.logins))
                self.assertIs(protocol.child_passes(outcome, self.recipe), fail_case is None)


if __name__ == "__main__":
    unittest.main()
