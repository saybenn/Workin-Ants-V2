"""One matching synthetic Consent write under the existing App scope, followed by rollback."""

import uuid


CASE = "matching-nonempty"
CASE_ID = "P0C-IMMUTABLE-01"
RELATED_ASSERTION = "vector.CONSENT-EMPTY.positive"
STATE_KEY = "consent_matching_prefix"
STAGE = "CONSENT_MATCHING_PREFIX"
SCHEMA = "workinants.cloud-f0-consent-matching-prefix-result.v1"
LEAF = "consent-matching-prefix-results.json"
PASS = "PASS_MATCHING_NONEMPTY_CONSENT_INSERT_AND_ROLLBACK_ONLY"
INPUT = "CONSENT_MATCHING_PREFIX_INPUT_UNCONFIRMED"
OBSERVATION = {"one_exact_proof": True, "same_transaction": True}
RESULT = {
    "case": CASE, "status": PASS, "one_bound_proof_inserted": True,
    "same_transaction_readback": True, "explicit_rollback_acknowledged": True,
    "app_and_issuer_closed": True, "tables_unchanged": 42, "original_triggers_verified": 100,
    "issued_grants_exact": 3, "exact_consent_residue_zero": True, "native_catalog_unchanged": True,
}


def replace_exact(text, before, after, protocol):
    protocol.require(text.count(before) == 1, INPUT)
    return text.replace(before, after)


def assemble(fixture_id, root, old):
    protocol, recipe = old.protocol, old.prepare
    previous, base_assets = recipe.assemble(fixture_id, root=root)
    blobs = recipe.source_inputs(root)
    namespace = uuid.UUID(fixture_id)
    user, security = (str(uuid.uuid5(namespace, name)) for name in ("synthetic-user", "synthetic-user-security"))
    roots = {model: str(uuid.uuid5(namespace, f"{CASE}/{model}")) for model, *_ in recipe.PREFIX}
    label = f"cloud-consent-matching-prefix.{namespace.hex}.{CASE}"
    context = recipe.quoted(label)
    source = recipe.case_sql("wrong-action", user, roots, label)
    preread = replace_exact(source["preread.sql"], "p.action IS DISTINCT FROM 'SH-008.v1'",
                            "p.action IS DISTINCT FROM 'SH-007.v1'", protocol)
    _, trial, _, tail = source["deny.sql"].split(";\n", 3)
    protocol.require(tail == "ROLLBACK;\n" and trial.startswith("INSERT INTO app.consent_logs\n"), INPUT)
    trial = replace_exact(trial, "'SH-008.v1'", "'SH-007.v1'", protocol)
    rendered = recipe.digest_sql(recipe.quoted(recipe.RENDERED))
    proof_id, presentation_id, content_id = (recipe.quoted(roots[model])
                                            for model in ("ConsentLog", "ConsentPresentation", "ConsentContentRevision"))
    projection = f"""jsonb_build_object('one_exact_proof',
    id={proof_id}::uuid AND user_id={recipe.quoted(user)}::uuid AND type='terms' AND version={context}
    AND accepted_at=(SELECT p.created_at FROM app.consent_presentation p WHERE p.id={presentation_id}::uuid)
    AND acceptance_key={context} AND fingerprint={recipe.digest_sql(context)}
    AND action_owner='consent_disclosure' AND action='SH-007.v1'
    AND context_owner='consent_disclosure' AND context_kind='ConsentLog' AND context_id={context}
    AND presentation_hash={rendered} AND presentation_id={presentation_id}::uuid AND content_revision_id={content_id}::uuid,
    'same_transaction',mutation_transaction_id=pg_current_xact_id()::text)"""
    zero = source["zero-case-residue.sql"]
    identity_prefix, suffix = base_assets["fresh-namespace.sql"].split("AND (NOT EXISTS", 1)
    protocol.require(user in identity_prefix and security in identity_prefix and suffix.endswith(";\n"), INPUT)
    assets = {name: base_assets[name] for name in ("identity-seed.sql", "identity-present.sql",
                                                   "trigger-observer.sql", "full42-state.sql")}
    assets.update({
        "fresh-namespace.sql": identity_prefix + "AND (" + zero.strip().removeprefix("SELECT ").removesuffix(";") + ");\n",
        "publisher.sql": source["publisher.sql"], "presentation.sql": source["presentation.sql"],
        "preread.sql": preread, "insert-proof.sql": trial + "\nRETURNING " + projection + ";\n",
        "read-proof.sql": "SELECT " + projection + f" FROM app.consent_logs WHERE id={proof_id}::uuid;\n",
        "rollback.sql": "ROLLBACK;\n", "zero-case-residue.sql": zero,
    })
    parser = recipe.parser()
    for name, kind, relation in (
        ("publisher.sql", "InsertStmt", "consent_content_revision"),
        ("presentation.sql", "InsertStmt", "consent_presentation"),
        ("insert-proof.sql", "InsertStmt", "consent_logs"),
        ("preread.sql", "SelectStmt", None), ("read-proof.sql", "SelectStmt", None),
        ("rollback.sql", "TransactionStmt", None), ("zero-case-residue.sql", "SelectStmt", None),
    ):
        statements = parser.parse_sql(assets[name])
        protocol.require(len(statements) == 1 and type(statements[0].stmt).__name__ == kind, INPUT)
        node = statements[0].stmt
        if relation is not None:
            protocol.require(node.relation.schemaname == "app" and node.relation.relname == relation
                             and len(node.returningList) == 1, INPUT)
        if name == "rollback.sql":
            protocol.require(node.kind.name == "TRANS_STMT_ROLLBACK", INPUT)
    grants = recipe.grants(blobs, user, roots)
    protocol.require([len(item["allowed_fields"]) for item in grants] == [24, 38, 64]
                     and grants[-1]["action"] == "SH-007.v1", INPUT)
    return {
        "schema": "workinants.cloud-f0-consent-matching-prefix-recipe.v1", "runtime": "NOT_RUN",
        "case_id": CASE_ID, "related_assertion": RELATED_ASSERTION, "fixture_run_id": fixture_id,
        "source8_history_sha256": previous["source8_history_sha256"],
        "full42_tables": previous["full42_tables"],
        "setup_only_trigger_exceptions": previous["setup_only_trigger_exceptions"],
        "source_pins": previous["source_pins"], "assertion_promotions": 0,
        "grants_in_order": grants, "grants_maximum": 3,
        "asset_sha256": {name: protocol.sha(sql.encode()) for name, sql in sorted(assets.items())},
    }, assets


def preread_expected(old):
    return {**old.protocol.preread_expectation("wrong-action"), "action_mismatch": False}


def identity(owner, native, recipe, old):
    operation = owner.operation
    return {"schema": SCHEMA, "run_id": operation["run_id"], "case": CASE,
            "fixture_run_id": recipe["fixture_run_id"], "container_id": owner.resources.cid,
            "volume_created_at": owner.resources.volume_birth, "source_commit": operation["source"]["commit"],
            "source_tree": operation["source"]["tree"], "packet_sha256": old.protocol.sha(owner.raw),
            "recipe_sha256": old.protocol.sha(old.protocol.canonical(recipe)),
            "native_baseline_sha256": owner.program.digest(native), "case_id": CASE_ID,
            "related_assertion": RELATED_ASSERTION}


def passes(value, recipe, old):
    protocol = old.protocol
    if (type(value) is not dict or value.get("status") != PASS or value.get("first_failure") is not None
            or value.get("complete_final_client_closure") is not True or value.get("evidence_complete") is not True
            or value.get("remote_outcome_unconfirmed") is not False or value.get("posture") != "D"
            or type(value.get("assertion_promotions")) is not int or value["assertion_promotions"] != 0
            or protocol.canonical(value.get("result")) != protocol.canonical(RESULT)):
        return False
    snapshots = value.get("table_observations")
    if type(snapshots) is not dict or set(snapshots) != {"before_seed", "after_seed", "after_cases"}:
        return False
    tables = recipe["full42_tables"]
    first, seeded, snapshots_after = (snapshots[k] for k in ("before_seed", "after_seed", "after_cases"))
    if not protocol.identity_only_delta(first, seeded, tables) or any(
            row["count"] != 0 or row["sha256"] != protocol.sha(b"[]") for row in first):
        return False
    if type(snapshots_after) is not dict or set(snapshots_after) != {CASE}:
        return False
    after = snapshots_after[CASE]
    if (type(after) is not dict or set(after) != {"rows", "excluded_issuer_grant_count"}
            or type(after["excluded_issuer_grant_count"]) is not int or after["excluded_issuer_grant_count"] != 3
            or not protocol.state_matches(seeded, after["rows"], tables)):
        return False
    operations = value.get("operations")
    if type(operations) is not list or not all(type(item) is dict and "stage" in item for item in operations):
        return False
    exact = {"preread.sql": preread_expected(old), "insert-proof.sql": OBSERVATION,
             "read-proof.sql": OBSERVATION, "rollback.sql": {"explicit_rollback_acknowledged": True}}
    focused = [row for row in operations if row["stage"] in exact]
    if protocol.canonical(focused) != protocol.canonical([
        {"stage": leaf, "exact_acknowledged_observation": True, "observed": observation}
        for leaf, observation in exact.items()
    ]):
        return False
    retention = [row for row in operations if row["stage"] == "ISSUER_RETENTION"]
    return (len(retention) == 1 and retention[0].get("all_21_columns_verified") is True
            and protocol.issuer_retention_matches(retention[0].get("observed"), 3)
            and [row.get("action") for row in operations if row["stage"] == "SCOPED_GRANT_BIND"]
            == [grant["action"] for grant in recipe["grants_in_order"]])


def coordinate(owner, native, recipe, assets, old):
    protocol, child = old.protocol, old.child
    protocol.require(recipe["grants_maximum"] == len(recipe["grants_in_order"]) == 3, INPUT)
    transport, adapter = child.supports(owner.blobs)
    actual = owner.observed_target()
    protocol.require(actual["container_id"] == owner.resources.cid
                     and actual["volume_created_at"] == owner.resources.volume_birth, "CONSENT_TARGET_IDENTITY")

    class Evidence(child.Evidence):
        def __init__(self):
            self.owner, self.program = owner, owner.program
            self.state = owner.report[STATE_KEY]
            self.safe_codes = child.FAILURES | adapter["CLOSED_ERRORS"] | {INPUT}
            self.value = {
                **identity(owner, native, recipe, old), "status": "IN_PROGRESS", "posture": "D", "assertion_promotions": 0,
                "current_stage": "AUTH", "current_case": None, "first_failure": None, "result": None, "operations": [],
                "table_observations": {"before_seed": None, "after_seed": None, "after_cases": {}},
                "complete_final_client_closure": False, "evidence_complete": True,
            }

        def stop(self, code):
            self.value["status"] = child.STOP
            if self.value["first_failure"] is None:
                self.value["first_failure"] = {"stage": self.value["current_stage"], "case": self.value["current_case"], "code": code}
                self.program.record_failure(STAGE, code)

        def finish(self):
            self.save()
            try:
                reference = self.program.write_safe(LEAF, self.value)
            except BaseException:
                self.value["evidence_complete"] = False
                self.stop("CONSENT_CHILD_EVIDENCE_UNCONFIRMED")
                raise protocol.Held("CONSENT_CHILD_EVIDENCE_UNCONFIRMED") from None
            self.state.pop("child_trace")
            return reference, self.value

    evidence = Evidence()
    context = adapter["render_context"](owner.blobs, evidence.allowed, lambda *items: owner.program.all_secrets.extend(items))
    adapter.update(owner=owner, runtime={"quote": context["quote"]}, context=context)

    class Session(transport.BoundedSession, context["Session"]):
        pass

    class Runner(child.Cases, adapter["CloudContext"], context["Coordinator"]):
        def __init__(self):
            super().__init__(owner, native, evidence, recipe, assets)
            self.packet = {"finite_caps": {"grant_instances_max": 3}}
            self.instances, self.sequence = {}, 0
            self.columns = context["GRANT_COLUMNS"]

        def session(self, role):
            return Session(role, self)

        def asset(self, leaf):
            text = self.assets[leaf]
            protocol.require(protocol.sha(text.encode()) == self.recipe["asset_sha256"][leaf], "CONSENT_RECIPE_DRIFT")
            return text

        def uncertain(self, code):
            owner.transport.unknown = owner.docker.remote_unknown = True
            evidence.stop(code)

        def observe(self, session, leaf, expected):
            evidence.stage(leaf, CASE)
            rows, acknowledged, errors = session.call(self.asset(leaf))
            protocol.require(protocol.acknowledged_observation(rows, acknowledged, errors, expected), INPUT)
            self.record({"stage": leaf, "exact_acknowledged_observation": True, "observed": protocol.strict_json(rows[0])})

        def exercise(self):
            evidence.stage("BEGIN_APP_TRANSACTION", CASE)
            session = self.session("wa_app_runtime")
            try:
                session.begin("read committed")
                backend = session.capture()
                self.record({"stage": "FRESH_APP_TUPLE_CAPTURE", "actual_read_committed": True})
                for leaf, grant in zip(("publisher.sql", "presentation.sql", "preread.sql"), recipe["grants_in_order"], strict=True):
                    evidence.stage("GRANT_BEFORE_" + leaf, CASE)
                    self.bind(session, backend, grant)
                    expected = preread_expected(old) if leaf == "preread.sql" else protocol.PREFIX_OBSERVATION
                    self.observe(session, leaf, expected)
                self.observe(session, "insert-proof.sql", OBSERVATION)
                self.observe(session, "read-proof.sql", OBSERVATION)
                evidence.stage("rollback.sql", CASE)
                rows, acknowledged, errors = session.call(self.asset("rollback.sql"))
                protocol.require(rows == [] and acknowledged is True and errors == "" and session.active is False, INPUT)
                self.record({"stage": "rollback.sql", "exact_acknowledged_observation": True,
                             "observed": {"explicit_rollback_acknowledged": True}})
            except BaseException as error:
                evidence.stop(evidence.allowed(error))
                raise
            finally:
                try:
                    exit_code = session.close()
                    protocol.require(session.closed is True and type(exit_code) is int and exit_code == 0,
                                     "CONSENT_APP_BACKEND_CLOSURE_UNCONFIRMED")
                except BaseException as error:
                    self.uncertain(evidence.allowed(error))
                    raise
                self.record({"stage": "APP_BACKEND_CLOSURE", "backend_absence_observed": True, "exit_code": exit_code})
            evidence.stage("ROLLBACK_POSTCHECKS", CASE)
            self.integrity()
            issuer_ids = self.retain(3)
            self.closed()
            protocol.require(self.raw("postgres", self.asset("zero-case-residue.sql")) == "t", "CONSENT_EXACT_RESIDUE_UNCONFIRMED")
            after = self.snapshot(issuer_ids)
            evidence.value["table_observations"]["after_cases"][CASE] = {
                "rows": after, "excluded_issuer_grant_count": len(issuer_ids)}
            protocol.require(protocol.state_matches(self.baseline, after, recipe["full42_tables"]),
                             "CONSENT_ROLLBACK_PARITY_UNCONFIRMED")
            evidence.value["result"] = dict(RESULT)

        def run(self):
            try:
                self.setup()
                self.exercise()
            except BaseException as error:
                evidence.stop(evidence.allowed(error))
            finally:
                if not owner.transport.unknown:
                    try:
                        self.closed()
                        evidence.value["complete_final_client_closure"] = True
                    except BaseException as error:
                        self.uncertain(evidence.allowed(error))
            if evidence.value["result"] == RESULT and evidence.value["first_failure"] is None:
                evidence.value.update(status=PASS, current_stage="COMPLETE", current_case=None)
            evidence.value["remote_outcome_unconfirmed"] = owner.transport.unknown
            return evidence.finish()

    return Runner().run()
