"""Offline tests for the Customer prior-fingerprint operation."""

from copy import deepcopy
import json
import os
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

import r1
import run

ROOT = Path(os.environ.get("WA_CUSTOMER_FINGERPRINT_TEST_ROOT", Path(__file__).resolve().parents[3]))
IDS = ("50fa5d51-e23b-4a18-8b90-6aa5a80216c1", "ba055c3e-dc2e-40f4-8ee7-c9ad4dc87dab")


class Offline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        customer = run.load_customer(ROOT)
        _, modules = customer.load_smoke(ROOT).mechanism()
        cls.S = modules[0].S
        cls.proof = run.route_node_mode(customer)
        cls.app = cls.S.unique_json((ROOT / r1.FIXTURE / "fixtures.json").read_bytes())
        fixture = cls.S.unique_json((ROOT / customer.PROOF / "fixture.json").read_bytes())
        pri = fixture["cases"]["primary"]
        grant = cls.app["grants"][r1.NAME]
        cls.binding = {"customer_id": pri["target"]["customerProfileId"], "receipt_id": pri["target"]["receiptId"],
                       "known_user": pri["target"]["userId"], "semantic_key": pri["request"]["semanticKey"],
                       "stored_fingerprint": run.PRIOR_FP, "r1_policy": "ctx01-source-fixture.v1", "node_policy": fixture["policyVersion"],
                       "node_allowed_fields_sha256": pri["fieldsSha256"],
                       "r1_allowed_fields_sha256": cls.S.sha("\n".join(grant["allowed_fields"]).encode())}
        cls.node = {"schema": cls.proof.NODE_SCHEMA, "status": cls.proof.NODE_PASS, "mode": run.MODE, "pools_ended": True,
                    "cases": {"conflict": {"status": "conflict", "steps": ["READ_ROW"],
                        "tuple": {"pid": 3002, "xid": "102", "backend_start_epoch": "1790000000.000001"}}}}

    def receipt(self, body, *, code=0):
        captured = SimpleNamespace(returncode=code, stderr=b"", stdout=json.dumps(body).encode())
        return self.proof.node_receipt(captured, run.MODE, self.S, [])

    def test_exact_current_mode_and_no_insert_receipt(self):
        self.assertEqual(self.receipt(self.node), self.node)
        for steps in ([], ["READ_EMPTY"], ["READ_ROW", "RECEIPT_INSERTED"]):
            variant = deepcopy(self.node)
            variant["cases"]["conflict"]["steps"] = steps
            with self.subTest(steps=steps), self.assertRaisesRegex(self.S.Held, self.proof.RESPONSE):
                self.receipt(variant)
        untouched = run.load_customer(ROOT).proof
        self.assertNotIn(run.MODE, untouched.MODES)

    def test_typed_prior_fingerprint_stop_is_preserved(self):
        body = {"schema": self.proof.STOP_SCHEMA, "status": "STOPPED", "stage": run.NODE_STAGE,
                "first_failure": {"side": "harness", "step": run.NODE_STAGE, "sqlstate": None},
                "attempts": {"primary": None, "peer": None}, "pools": "END_RESOLVED"}
        self.assertEqual(self.receipt(body, code=1), body)
        body["first_failure"]["step"] = "UNREGISTERED_STEP"
        with self.assertRaisesRegex(self.S.Held, self.proof.RESPONSE):
            self.receipt(body, code=1)

    def scope(self, grants):
        binding = self.binding
        receipt = None if not grants else {"id": binding["receipt_id"], "fingerprint": run.PRIOR_FP,
            "state": "committed", "semantic_key": binding["semantic_key"], "result_digest": "a" * 64,
            "mutation_xid": "100", "stored_fingerprint_exact": True, "stored_digest_exact": True}
        values = []
        for index in range(grants):
            prefix = "r1" if index == 0 else "node"
            values.append({"id": IDS[index], "target_id": binding["customer_id"], "target_kind": "CustomerProfile",
                "principal": binding["known_user"], "service_principal_null": True, "role": "wa_app_runtime", "issuer": "wa_context_issuer",
                "owner": "customer_buyer_profile", "action": "SH-004.v1", "purpose": "provision",
                "policy": binding[prefix + "_policy"], "security_generation": 0, "source_generation": 0,
                "field_count": 208 if index == 0 else 179, "fields_sha256": binding[prefix + "_allowed_fields_sha256"],
                "row_sha256": str(index + 1) * 64, "metadata_exact": True,
                "pid": 3001 + index, "xid": str(100 + 2 * index), "issuer_xid": str(101 + 2 * index)})
        return {"receipt": receipt, "group": {"total": 7 if grants else 0, "xid": "100" if grants else None,
                                              "distinct_xids": 1 if grants else 0},
                "grant_rows": values, "distinct_grant_tokens": grants, "restricted_clients": 0}

    def full(self, grants):
        empty = self.S.sha(b"[]")
        counts = {**self.app["committed_expected_counts"], run.GRANT_TABLE: grants}
        return {name: {"count": amount if grants else 0,
                       "rows_sha256": self.S.sha((name + str(amount)).encode()) if grants and amount else empty}
                for name, amount in counts.items()}

    def check(self, phase, count, previous=None, complete=None, scope=None):
        full = self.full(count) if complete is None else complete
        scope = self.scope(count) if scope is None else scope
        self.proof.check_full42_shape(full, self.app["setup_expected_counts"], self.S)
        run.shape_scope(scope, self.S, self.proof)
        run.compare(phase, full, scope, previous, self.node if phase == "conflict" else None, self.binding, self.app, self.S)
        return full, scope

    def test_independent_snapshot_allows_only_new_exact_issuer_grant(self):
        baseline = self.check("unborn", 0)
        ready = self.check("r1", 1, baseline)
        self.check("conflict", 2, ready)
        for table in ("app.users", "platform.runtime_effect_receipt", "platform.runtime_work_item"):
            with self.subTest(table=table):
                drift = self.full(2)
                drift[table]["rows_sha256"] = "a" * 64
                with self.assertRaisesRegex(self.S.Held, run.STATE):
                    self.check("conflict", 2, ready, complete=drift)
        for which, key, value in ((0, "row_sha256", "c" * 64), (1, "xid", "999"),
                                  (1, "issuer_xid", "102"), (1, "fields_sha256", "e" * 64)):
            drift = self.scope(2)
            drift["grant_rows"][which][key] = value
            with self.subTest(key=key), self.assertRaisesRegex(self.S.Held, run.STATE):
                self.check("conflict", 2, ready, scope=drift)
        drift = self.scope(2)
        drift["receipt"]["fingerprint"] = run.APP_FP
        with self.assertRaisesRegex(self.S.Held, run.STATE):
            self.check("conflict", 2, ready, scope=drift)

    def test_r1_executes_one_unmodified_fixture_and_no_work(self):
        calls = []
        fixture = self.app

        class Base:
            def __init__(self):
                self.evidence = SimpleNamespace(value={"results": []}, save=Mock())
                self.packet = fixture
                self.source_committed = self.scheduled = False
                self.instances = {}

            def setup(self):
                calls.append("setup")

            def run_case(self, case):
                calls.append(case)
                self.source_committed = True
                self.instances[1] = {}
                self.evidence.value["results"].append({"case": case["name"], "claim": case["claim"]})

            def native_parity(self, stage):
                calls.append(stage)

        owner = r1.restrict(lambda context, base: Base, self.S)(None, None)()
        owner.execute()
        wanted = next(case for case in fixture["cases"] if case["name"] == r1.NAME)
        self.assertEqual(calls, ["setup", wanted, "FINAL_FULL_NATIVE_PARITY"])
        self.assertEqual(owner.evidence.value["status"], r1.PASS)
        self.assertFalse(owner.scheduled)
        owner = r1.restrict(lambda context, base: Base, self.S)(None, None)()
        owner.packet = {**fixture, "cases": [{**wanted, "grant": "update"}]}
        with self.assertRaisesRegex(self.S.Held, r1.CODE):
            owner.execute()
        self.assertEqual(len(calls), 3)
