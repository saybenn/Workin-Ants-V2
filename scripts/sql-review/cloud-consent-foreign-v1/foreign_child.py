"""Run the finite foreign Consent controls using the accepted App transport."""

import foreign_protocol as protocol
import prepare

CODES = {
    "FOREIGN_CHILD_UNCONFIRMED", "FOREIGN_RECIPE_DRIFT", "FOREIGN_TARGET_IDENTITY",
    "FOREIGN_STATE_UNCONFIRMED", "FOREIGN_IDENTITY_SCOPE_UNCONFIRMED",
    "FOREIGN_PREFIX_UNCONFIRMED", "FOREIGN_PREREQUISITES_UNCONFIRMED", "FOREIGN_GUARD_UNCONFIRMED",
    "FOREIGN_SYNTHETIC_PRESENTATION_TIME", "FOREIGN_ISSUER_EXCLUSIONS", "FOREIGN_ISSUER_RETENTION_UNCONFIRMED",
    "FOREIGN_APP_BACKEND_CLOSURE_UNCONFIRMED",
}


def coordinate(owner, native, recipe, assets, prior):
    common = prior.protocol
    protocol.need(tuple(case["name"] for case in recipe["cases"]) == tuple(protocol.CASES)
                  and recipe["grants_maximum"] == protocol.COUNTS[-1], "FOREIGN_RECIPE_DRIFT")
    transport, adapter = prior.child.supports(owner.blobs)
    target = owner.observed_target()
    protocol.need(target["container_id"] == owner.resources.cid and target["volume_created_at"] == owner.resources.volume_birth,
                  "FOREIGN_TARGET_IDENTITY")

    class Evidence(prior.child.Evidence):
        def __init__(self):
            self.owner, self.program = owner, owner.program
            self.state = owner.report["consent_foreign"]
            self.safe_codes = CODES | prior.child.FAILURES | adapter["CLOSED_ERRORS"]
            operation = owner.operation
            self.value = {
                "schema": protocol.RESULT_SCHEMA, "status": "IN_PROGRESS", "run_id": operation["run_id"],
                "container_id": owner.resources.cid, "volume_created_at": owner.resources.volume_birth,
                "fixture_run_id": recipe["fixture_run_id"], "source_commit": operation["source"]["commit"],
                "source_tree": operation["source"]["tree"], "packet_sha256": protocol.sha(owner.raw),
                "consent_recipe_sha256": protocol.sha(protocol.canonical(recipe)),
                "full_native_baseline_sha256": self.program.digest(native), "case_id": protocol.CASE_ID,
                "assertion_id": protocol.ASSERTION, "case_order": list(protocol.CASES),
                "operations": [], "results": [], "table_observations": {"before_seed": None, "after_seed": None, "after_cases": {}},
                "first_failure": None, "current_stage": "AUTH", "current_case": None,
                "complete_final_client_closure": False, "remote_outcome_unconfirmed": False,
                "evidence_complete": True, "assertion_promotions": 0, "posture": "D",
            }

        def stop(self, code):
            safe = code if type(code) is str and code in self.safe_codes else "FOREIGN_CHILD_UNCONFIRMED"
            self.value["status"] = protocol.STOP
            if self.value["first_failure"] is None:
                self.value["first_failure"] = {"stage": self.value["current_stage"],
                                               "case": self.value["current_case"], "code": safe}
                self.program.record_failure(protocol.STAGE, safe)

        def finish(self):
            self.save()
            try:
                leaf = self.program.write_safe(protocol.RESULT_LEAF, self.value)
            except BaseException:
                self.value["evidence_complete"] = False
                self.stop("CONSENT_CHILD_EVIDENCE_UNCONFIRMED")
                raise protocol.Held("CONSENT_CHILD_EVIDENCE_UNCONFIRMED") from None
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
            self.packet = {"finite_caps": {"grant_instances_max": protocol.COUNTS[-1]}}
            self.instances, self.sequence = {}, 0
            self.columns = context["GRANT_COLUMNS"]
            self.observations = self.evidence.value["table_observations"]

        def session(self, role):
            return Session(role, self)

        def uncertain(self, code):
            self.owner.transport.unknown = True
            self.owner.docker.remote_unknown = True
            self.evidence.stop(code)

        def snapshot(self, grant_ids=()):
            text = protocol.snapshot_sql(self.asset("full42-state.sql"), grant_ids, common)
            observed = common.strict_json(self.raw("postgres", text))
            protocol.need(common.state_matches(observed, observed, recipe["full42_tables"]), "FOREIGN_STATE_UNCONFIRMED")
            return observed

        def retain(self, name, count):
            ids = tuple(value["id"] for value in self.instances.values())
            protocol.need(len(ids) == count and len(set(ids)) == len(ids), "FOREIGN_ISSUER_RETENTION_UNCONFIRMED")
            statements = []
            for value in self.instances.values():
                fields = " AND ".join(f"g.{key} IS NOT DISTINCT FROM ({value['values'][key]})" for key in self.columns)
                statements.append("SELECT (" + fields + ") AS exact,g.issuer_service=session_user::text AS issuer_owned, "
                                  "g.revoked_at IS NULL AS revoked_false,g.expires_at>clock_timestamp() AS unexpired "
                                  "FROM platform.database_action_grant g WHERE g.id=" + value["values"]["id"])
            sql = ("SELECT jsonb_build_object('exact_count',count(*),'all_immutable_fields_equal',coalesce(bool_and(exact),false),"
                   "'issuer_owned',coalesce(bool_and(issuer_owned),false),'revoked_false',coalesce(bool_and(revoked_false),false),"
                   "'unexpired',coalesce(bool_and(unexpired),false)) FROM (" + " UNION ALL ".join(statements) + ") observed;")
            actual = common.strict_json(self.raw("wa_context_issuer", sql))
            protocol.need(len(self.columns) == 21 and protocol.canonical(actual) == protocol.canonical(protocol.retention_expected(count)),
                          "FOREIGN_ISSUER_RETENTION_UNCONFIRMED")
            self.record({"stage": "ISSUER_RETENTION", "case": name, "grants_exact": count,
                         "all_21_columns_verified": True, "observed": actual})
            return ids

        def setup(self):
            self.auth()
            self.evidence.stage("SYNTHETIC_IDENTITIES")
            self.integrity()
            start = self.snapshot()
            self.observations["before_seed"] = start
            self.evidence.save()
            protocol.need(all(row["count"] == 0 and row["sha256"] == protocol.sha(b"[]") for row in start),
                          "FOREIGN_STATE_UNCONFIRMED")
            self.commit("postgres", self.asset("identity-seed.sql"), "TRUSTED_TWO_IDENTITY_FIXTURES_ONLY")
            self.integrity()
            self.baseline = self.snapshot()
            self.observations["after_seed"] = self.baseline
            self.evidence.save()
            protocol.need(self.raw("postgres", self.asset("identity-present.sql")) == "t"
                          and protocol.identity_delta(start, self.baseline, recipe["full42_tables"], common),
                          "FOREIGN_IDENTITY_SCOPE_UNCONFIRMED")

        def acknowledged(self, session, name, leaf):
            rows, ack, errors = session.call(self.asset(f"{name}/{leaf}"))
            protocol.need(ack is True and errors == "" and type(rows) is list and len(rows) == 1 and len(rows[0]) <= 1024,
                          "FOREIGN_PREREQUISITES_UNCONFIRMED")
            return common.strict_json(rows[0])

        def case(self, spec, index):
            name = spec["name"]
            factor = spec["factor"]
            self.evidence.stage("BEGIN_APP_TRANSACTION", name)
            self.closed()
            session = self.session("wa_app_runtime")
            denied = None
            try:
                session.begin("read committed")
                backend = session.capture()
                self.record({"stage": "FRESH_APP_TUPLE_CAPTURE", "actual_read_committed": True})
                stages = tuple(spec["grant_stages"])
                expected = ("publisher.sql", "alternate-publisher.sql", "presentation.sql", "preread.sql") \
                    if name == "foreign-content" else ("publisher.sql", "presentation.sql", "preread.sql")
                protocol.need(stages == expected and factor == protocol.CASES[name][0], "FOREIGN_RECIPE_DRIFT")
                presented, preread, alternate = None, None, False
                for leaf, scope in zip(stages, spec["grants_in_order"], strict=True):
                    self.evidence.stage(leaf, name)
                    self.bind(session, backend, scope)
                    observation = self.acknowledged(session, name, leaf)
                    if leaf == "preread.sql":
                        protocol.need(protocol.canonical(observation) == protocol.canonical(protocol.expected_preread(name)),
                                      "FOREIGN_PREREQUISITES_UNCONFIRMED")
                        preread = observation
                        self.record({"stage": leaf, "case": name, "observed": preread})
                    else:
                        protocol.need(protocol.canonical(observation) == protocol.canonical(common.PREFIX_OBSERVATION),
                                      "FOREIGN_PREFIX_UNCONFIRMED")
                        self.record({"stage": leaf, "case": name, "exact_uncommitted_prefix": True})
                        alternate = alternate or leaf == "alternate-publisher.sql"
                    if leaf == "presentation.sql":
                        presented = self.acknowledged(session, name, "anchor.sql")
                        protocol.need(protocol.anchor(presented), "FOREIGN_SYNTHETIC_PRESENTATION_TIME")
                        self.record({"stage": "VISIBLE_BEFORE_PROOF_SCOPE", "case": name, "observed": presented})
                self.evidence.stage("EXACT_CONSENT_GUARD_DENIAL", name)
                sql = protocol.bind_time(self.asset(f"{name}/deny.sql"), presented["presented_at"])
                rows, ack, errors = session.call(sql)
                denied = protocol.denial_receipt(name, session.process.poll(), rows, ack, errors)
                self.record({"stage": "EXACT_CONSENT_GUARD_DENIAL", "diagnostic": denied, "case": name})
                protocol.need(denied is not None, "FOREIGN_GUARD_UNCONFIRMED")
            except BaseException as error:
                self.evidence.stop(self.evidence.allowed(error))
                raise
            finally:
                try:
                    code = session.close()
                    protocol.need(session.closed is True and type(code) is int and code in (0, 3)
                                  and (denied is None or code == 3), "FOREIGN_APP_BACKEND_CLOSURE_UNCONFIRMED")
                except BaseException as error:
                    self.uncertain(self.evidence.allowed(error))
                    raise
                self.record({"stage": "APP_BACKEND_CLOSED", "backend_absence_observed": True, "exit_code": code})
            self.evidence.stage("CONSENT_ROLLBACK_POSTCHECKS", name)
            self.integrity()
            ids = self.retain(name, protocol.COUNTS[index + 1])
            self.closed()
            after = self.snapshot(ids)
            self.observations["after_cases"][name] = {"rows": after, "excluded_issuer_grant_count": len(ids)}
            self.evidence.save()
            protocol.need(self.raw("postgres", self.asset(f"{name}/zero-case-residue.sql")) == "t"
                          and common.state_matches(self.baseline, after, recipe["full42_tables"]), "FOREIGN_STATE_UNCONFIRMED")
            self.closed()
            self.evidence.value["results"].append({
                "case": name, "factor": factor, "status": "PASS_EXACT_DENIED_ROLLBACK_ONLY",
                "diagnostic": denied, "anchor": presented, "preread": preread,
                "alternate_content_present": alternate, "omitted_relation_only": name in protocol.EDGES,
                "bound_time_verified": True, "app_and_issuer_closed": True, "tables_unchanged": 42,
                "original_triggers_verified": 100, "issued_grants_exact": len(ids), "exact_case_residue_zero": True,
                "native_catalog_unchanged": True,
            })
            self.evidence.save()

        def run(self):
            try:
                self.setup()
                for index, spec in enumerate(recipe["cases"]):
                    self.case(spec, index)
            except BaseException as error:
                self.evidence.stop(self.evidence.allowed(error))
            finally:
                if not owner.transport.unknown:
                    try:
                        self.closed()
                        self.evidence.value["complete_final_client_closure"] = True
                    except BaseException as error:
                        self.uncertain(self.evidence.allowed(error))
            if len(self.evidence.value["results"]) == len(protocol.CASES) and self.evidence.value["first_failure"] is None:
                self.evidence.value.update(status=protocol.PASS, current_stage="COMPLETE", current_case=None)
            self.evidence.value["remote_outcome_unconfirmed"] = owner.transport.unknown
            return self.evidence.finish()

    return Runner().run()
