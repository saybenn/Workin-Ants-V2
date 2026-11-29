"""Offline typed receipt and independent Work grant evidence checks."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import unittest

import race_protocol
import render
import run

ROOT = Path(os.environ.get("WA_KNOWN_WORK_CLAIM_RACE_TEST_ROOT", Path(__file__).resolve().parents[3]))
TIME = 1790000000000
IDS = ("13ec022b-0a0d-4ada-9c05-ed4e11faa1dc", "6f9fcaf3-7bb9-4afa-952f-a44ef93e4052",
       "c499424b-6f31-48b4-8302-428a342422db", "4d4d9c0e-a588-48a0-868d-1921e7591439")


def receipt():
    lease = {"fence": 1, "deadline_ms": TIME + 18000, "lease_digest_sha256": "d" * 64}
    return {"schema": render.SCHEMA, "phase": "CLAIM", "sequence": 3, "status": "PHASE_PASS", "pools_closed": True,
            "outcome": "single_winner", "lease": lease, "issuer_overlap": True, "preupdate_both": True,
            "participants": [{"label": label, "outcome": "claimed" if index == 0 else "unavailable", "update_rows": int(index == 0),
                              "lease": lease if index == 0 else None,
                              "runtime": {"pid": 1000 + 2 * index, "xid": str(7000 + 2 * index), "terminal": "commit"},
                              "issuer": {"pid": 1001 + 2 * index, "xid": str(7001 + 2 * index), "terminal": "commit",
                                         "grant_id": IDS[index + 2]}} for index, label in enumerate(("first", "second"))]}


class Offline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.owner = run.load_work(ROOT)
        _, (basis, _, _) = cls.owner.load_smoke(ROOT).mechanism()
        cls.S = basis.S
        old = ROOT / run.WORK / "child/validate.py"
        cls.proof = race_protocol.bind(run.module(old, old.read_bytes(), "_workinants_claim_race_test_prior_validator"))
        cls.worker = json.loads((ROOT / run.WORK / "child/worker-fixture.json").read_text())

    def parse(self, value):
        return self.proof.receipt(json.dumps(value).encode(), "CLAIM", acknowledged=True, process_exit=None, server_ms=TIME)

    def test_exact_unchanged_derivation_and_finite_scope(self):
        prior = (ROOT / render.ORIGINAL).read_bytes()
        stored = (run.SCRIPT / "child" / (render.ENTRY + ".txt")).read_bytes()
        self.assertEqual(render.child(prior), stored)
        with self.assertRaisesRegex(ValueError, render.CODE):
            render.child(prior + b"\n")
        changed = run.load_work(ROOT, race=True)
        self.assertEqual(changed.PHASES, race_protocol.PHASES)
        self.assertEqual(changed.CHECKPOINT_DELTAS["CLAIM"], {changed.WORK: 0, changed.GRANTS: 2})
        self.assertEqual(changed.node_session.ENTRY, render.ENTRY)
        self.assertEqual(self.owner.CHECKPOINT_DELTAS["CLAIM"][self.owner.GRANTS], 1)

    def test_exact_preupdate_overlap_one_winner_and_distinct_tuples(self):
        value = receipt()
        self.assertEqual(self.parse(value), value)
        for key in ("issuer_overlap", "preupdate_both"):
            with self.subTest(key=key), self.assertRaisesRegex(self.proof.Held, race_protocol.VALIDATION):
                self.parse({**value, key: False})
        wrong_fence = {**value, "lease": {**value["lease"], "fence": True}}
        with self.assertRaises(self.proof.Held):
            self.parse(wrong_fence)
        reused = deepcopy(value)
        reused["participants"][1]["issuer"]["xid"] = "7001"
        with self.assertRaises(self.proof.Held):
            self.parse(reused)
        double = deepcopy(value)
        double["participants"][1].update(outcome="claimed", update_rows=1, lease=double["lease"])
        with self.assertRaises(self.proof.Held):
            self.parse(double)

    def test_independent_grants_bind_two_fresh_exact_participants(self):
        value = self.parse(receipt())
        scope = self.worker["grants"]["claim-0"]
        fields = sha256("\n".join(scope["allowedFields"]).encode()).hexdigest()
        common = {"issuer_service": "wa_context_issuer", "role": scope["login"], "owner": scope["owner"], "action": scope["action"],
                  "purpose": scope["purpose"], "target_kind": scope["targetKind"], "target_id": scope["targetId"],
                  "security_generation": 0, "source_generation": 0, "policy": "wa-p0d-known-work.v1", "fields_sha256": fields,
                  "identity_exact": True, "metadata_exact": True}
        old = [{**common, "id": identity, "pid": 900 + index, "runtime_xid": str(500 + 2 * index),
                "issuer_xid": str(501 + 2 * index), "row_sha256": "a" * 64} for index, identity in enumerate(IDS[:2])]
        new = [{**common, "id": entry["issuer"]["grant_id"], "pid": entry["runtime"]["pid"], "runtime_xid": entry["runtime"]["xid"],
                "issuer_xid": entry["issuer"]["xid"], "row_sha256": "b" * 64} for entry in value["participants"]]
        full = {"count": 4, "distinct_hashes": 4, "grants": old + new}
        race = run.load_work(ROOT, race=True)
        self.assertIsNone(self.owner.grant_readback(full, self.S, self.proof))
        self.assertEqual(len(race.grant_readback(full, self.S, self.proof)["grants"]), 4)
        excessive = {"count": 5, "distinct_hashes": 5, "grants": [*old, *new, new[0]]}
        self.assertIsNone(race.grant_readback(excessive, self.S, self.proof))
        self.assertEqual(self.proof.grant_observation("CLAIM", full, old, self.worker, value), "7000")
        for index, key, replacement in ((0, "row_sha256", "c" * 64), (2, "issuer_xid", "7999"), (3, "pid", 1),
                                       (2, "source_generation", 1)):
            wrong = deepcopy(full)
            wrong["grants"][index][key] = replacement
            with self.subTest(key=key), self.assertRaises(self.proof.Held):
                self.proof.grant_observation("CLAIM", wrong, old, self.worker, value)

    def test_race_uncertainty_is_sticky(self):
        stop = {"schema": render.SCHEMA, "phase": "CLAIM", "sequence": 3, "status": "STOPPED", "pools_closed": True,
                "code": "RACE_UNCONFIRMED", "outcome_unconfirmed": True}
        parsed = self.proof.receipt(json.dumps(stop).encode(), "CLAIM", acknowledged=False, process_exit=1, server_ms=TIME)
        self.assertEqual(parsed, stop)
        stop["outcome_unconfirmed"] = False
        with self.assertRaises(self.proof.Held):
            self.proof.receipt(json.dumps(stop).encode(), "CLAIM", acknowledged=False, process_exit=1, server_ms=TIME)
