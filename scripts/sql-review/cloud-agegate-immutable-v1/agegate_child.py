"""Run the four finite table-permission denials inside the verified source8 owner."""

import agegate_protocol as protocol
import prepare

STOP = "STOPPED_OR_UNCONFIRMED"
ACTIVE = ("postgres", prepare.APP)
CODES = {
    "AGEGATE_CHILD_UNCONFIRMED", "AGEGATE_RECIPE_DRIFT", "AGEGATE_TARGET_IDENTITY",
    "AGEGATE_SEED_SCOPE_UNCONFIRMED", "AGEGATE_AUTH_UNCONFIRMED", "AGEGATE_APP_TUPLE_DRIFT",
    "AGEGATE_APP_BACKEND_CLOSURE_UNCONFIRMED", "AGEGATE_ACL_UNCONFIRMED",
    "AGEGATE_NATIVE_PARSER_PIN", "AGEGATE_NATIVE_PARSER_SHAPE",
    protocol.STATE, protocol.NATIVE,
}


def coordinate(owner, native, recipe, assets, prior):
    """Reapply the reviewed App transport and bounded Postgres observers."""
    expected_order = [{"name": name, "table": table, "verb": verb, "login": prepare.APP, "expected_sqlstate": "42501"}
                      for name, (table, verb) in prepare.CASES.items()]
    prepare.need(recipe["cases"] == expected_order and recipe["issuer_grants"] == 0, "AGEGATE_RECIPE_DRIFT")
    transport, adapter = prior.child.supports(owner.blobs)
    actual = owner.observed_target()
    prepare.need(actual["container_id"] == owner.resources.cid and actual["volume_created_at"] == owner.resources.volume_birth,
                 "AGEGATE_TARGET_IDENTITY")
    parse_native = protocol.native_parser(owner.blobs[prepare.NATIVE_PARSER])

    class Evidence(prior.child.Evidence):
        def __init__(self):
            self.owner, self.program = owner, owner.program
            self.state = owner.report["agegate_immutable"]
            self.safe_codes = CODES | prior.child.FAILURES | adapter["CLOSED_ERRORS"]
            operation = owner.operation
            self.value = {
                "schema": protocol.RESULT_SCHEMA, "status": "IN_PROGRESS", "run_id": operation["run_id"],
                "container_id": owner.resources.cid, "volume_created_at": owner.resources.volume_birth,
                "source_commit": operation["source"]["commit"], "source_tree": operation["source"]["tree"],
                "packet_sha256": prepare.sha(owner.raw), "agegate_recipe_sha256": prepare.sha(prepare.canonical(recipe)),
                "full_native_baseline_sha256": self.program.digest(native),
                "case_id": prepare.CASE_ID, "assertion_id": prepare.ASSERTION, "case_order": list(prepare.CASES),
                "operations": [], "results": [], "readbacks": {}, "unborn": None, "seeded": None,
                "first_failure": None, "current_stage": "AUTH", "current_case": None,
                "complete_final_client_closure": False, "remote_outcome_unconfirmed": False,
                "evidence_complete": True, "assertion_promotions": 0, "posture": "D",
            }

        def stop(self, code):
            safe = code if type(code) is str and code in self.safe_codes else "AGEGATE_CHILD_UNCONFIRMED"
            self.value["status"] = STOP
            if self.value["first_failure"] is None:
                self.value["first_failure"] = {"stage": self.value["current_stage"],
                                               "case": self.value["current_case"], "code": safe}
                self.program.record_failure(prepare.STAGE, safe)

        def finish(self):
            self.save()
            try:
                leaf = self.program.write_safe(protocol.RESULT_LEAF, self.value)
            except BaseException:
                self.value["evidence_complete"] = False
                self.stop("CONSENT_CHILD_EVIDENCE_UNCONFIRMED")
                raise prepare.Held("CONSENT_CHILD_EVIDENCE_UNCONFIRMED") from None
            self.state.pop("child_trace")
            return leaf, self.value

    evidence = Evidence()
    context = adapter["render_context"](owner.blobs, evidence.allowed, lambda *values: owner.program.all_secrets.extend(values))
    adapter.update(owner=owner, runtime={"quote": context["quote"]}, context=context)

    class Session(transport.BoundedSession, context["Session"]):
        pass

    class Runner(prior.child.Cases, adapter["CloudContext"], context["Coordinator"]):
        def __init__(self):
            super().__init__(owner, native, evidence, recipe, assets)
            self.packet = {"finite_caps": {"grant_instances_max": 0}}

        def session(self, role):
            prepare.need(role in ACTIVE, "AGEGATE_AUTH_UNCONFIRMED")
            return Session(role, self)

        def uncertain(self, code):
            self.owner.transport.unknown = True
            self.owner.docker.remote_unknown = True
            self.evidence.stop(code)

        def snapshot_tables(self):
            tables = protocol.strict_json(self.raw("postgres", self.asset("full42-state.sql")))
            prepare.need(protocol.safe_full42(tables, recipe["full42_tables"]), protocol.STATE)
            return tables

        def retained_state(self):
            table_fingerprints = self.snapshot_tables()
            scoped = protocol.strict_json(self.raw("postgres", self.asset("fixture-scope.sql")))
            prepare.need(protocol.safe_scope(scoped), protocol.STATE)
            return {"full42": table_fingerprints, "fixture": scoped}

        def setup(self):
            self.auth()
            self.evidence.stage("FRESH_AGEGATE_TARGET")
            self.integrity()
            empty = self.snapshot_tables()
            self.evidence.value["unborn"] = empty
            self.evidence.save()
            prepare.need(protocol.unborn(empty, recipe["full42_tables"]), protocol.STATE)
            self.evidence.stage("RETAINED_SYNTHETIC_AGEGATE_FIXTURE")
            self.commit("postgres", self.asset("fixture-seed.sql"), "TRUSTED_AGEGATE_SEED_ONLY")
            self.integrity()
            self.baseline = self.retained_state()
            self.evidence.value["seeded"] = self.baseline
            self.evidence.save()
            prepare.need(protocol.seeded(self.baseline["full42"], recipe["full42_tables"])
                         and protocol.accept_scope(self.baseline["fixture"]), "AGEGATE_SEED_SCOPE_UNCONFIRMED")

        def case(self, name, verb):
            self.evidence.stage("BEGIN_AGEGATE_APP_TRANSACTION", name)
            self.closed()
            session = self.session(prepare.APP)
            denial = None
            try:
                session.begin("read committed")
                backend = session.capture()
                scope_rows, ack, errors = session.call(self.asset(f"{name}/acl.sql"))
                acl = None
                if ack is True and not errors and len(scope_rows) == 1 and len(scope_rows[0]) <= 1024:
                    acl = protocol.strict_json(scope_rows[0])
                ok = protocol.accept_acl(acl)
                if ok:
                    self.record({"stage": "APP_NATIVE_ACL", "case": name, "observed": acl})
                prepare.need(ok, "AGEGATE_ACL_UNCONFIRMED")
                same = session.capture() == backend
                self.record({"stage": "APP_TUPLE_RECAPTURE", "case": name, "same_app_tuple": same})
                prepare.need(same, "AGEGATE_APP_TUPLE_DRIFT")
                self.evidence.stage("EXPECTED_APP_TABLE_ACL_DENIAL", name)
                sql = self.asset(f"{name}/deny.sql")
                rows, ack, errors = session.call(sql)
                denial = protocol.guard_receipt(name, parse_native, sql, acl, session.process.poll(), rows, ack, errors)
                self.record({"stage": "APP_NATIVE_DENIAL", "case": name, "diagnostic": denial})
                prepare.need(denial is not None, protocol.NATIVE)
            except BaseException as error:
                self.evidence.stop(self.evidence.allowed(error))
                raise
            finally:
                try:
                    code = session.close()
                    prepare.need(session.closed is True and type(code) is int and code in (0, 3)
                                 and (denial is None or code == 3), "AGEGATE_APP_BACKEND_CLOSURE_UNCONFIRMED")
                except BaseException as error:
                    self.uncertain(self.evidence.allowed(error))
                    raise
                self.record({"stage": "APP_BACKEND_CLOSED", "case": name, "exact_backend_absence": True, "exit_code": code})
            self.evidence.stage("POST_DENIAL_AGEGATE_READBACK", name)
            self.integrity()
            after = self.retained_state()
            self.closed()
            self.evidence.value["readbacks"][name] = after
            self.evidence.save()
            prepare.need(after == self.baseline, protocol.STATE)
            self.evidence.value["results"].append({
                "case": name, "verb": verb, "status": "PASS_EXACT_APP_TABLE_ACL_ROLLBACK",
                "diagnostic": denial, "acl": acl, "same_app_tuple": same, "after": after,
                "app_backend_absent": True, "all_other_clients_absent": True,
                "all_100_triggers_restored": True, "native_catalog_unchanged": True,
            })
            self.evidence.save()

        def run(self):
            try:
                self.setup()
                for name, (_, verb) in prepare.CASES.items():
                    self.case(name, verb)
            except BaseException as error:
                self.evidence.stop(self.evidence.allowed(error))
            finally:
                if not owner.transport.unknown:
                    try:
                        self.closed()
                        self.evidence.value["complete_final_client_closure"] = True
                    except BaseException as error:
                        self.uncertain(self.evidence.allowed(error))
            if len(self.evidence.value["results"]) == len(prepare.CASES) and self.evidence.value["first_failure"] is None:
                self.evidence.value.update(status=protocol.PASS, current_stage="COMPLETE", current_case=None)
            self.evidence.value["remote_outcome_unconfirmed"] = owner.transport.unknown
            return self.evidence.finish()

    return Runner().run()
