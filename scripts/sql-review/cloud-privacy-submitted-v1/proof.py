"""Observe one submitted PrivacyRequest and one missing-evidence rollback."""

import re

from prepare_submitted_only import ACTION, DECISION, EVIDENCE_SCHEMA, MODEL, OWNER


ORDER = ('submitted.sql', 'missing-proof.sql')
MARKER = 'WA_PRIVACY_SUBMITTED_BEFORE_CONSTRAINTS'
FORCE = 'SET CONSTRAINTS ALL IMMEDIATE;\n'
PASS = 'PASS_EXACT_SUBMITTED_PRIVACY_INSERT_AND_MISSING_PROOF_ROLLBACK_ONLY'
GLOBAL_CLIENTS = ("SELECT count(*) FROM pg_catalog.pg_stat_activity WHERE backend_type='client backend' "
                  'AND pid<>pg_catalog.pg_backend_pid();')
MESSAGE = 'missing exact atomic owner proof for PrivacyRequest'
GRANTS = 'platform.database_action_grant'
RETENTION_UNCONFIRMED = 'PRIVACY_SUBMITTED_ISSUER_RETENTION_UNCONFIRMED'
WRITE_TABLES = {'app.privacy_requests', 'platform.runtime_command_receipt', 'platform.owner_mutation_evidence'}
SEED_TABLES = {'app.users', 'app.user_security_profiles'}
HEX = re.compile(r'[a-f0-9]{64}\Z')
FAILURES = {
    'PRIVACY_SUBMITTED_AUTH_UNCONFIRMED', 'PRIVACY_SUBMITTED_CLIENT_CLOSURE_UNCONFIRMED',
    'PRIVACY_SUBMITTED_STATE_UNCONFIRMED', 'PRIVACY_SUBMITTED_PREFIX_UNCONFIRMED',
    'PRIVACY_SUBMITTED_EXPECTED_DENIAL_UNCONFIRMED', 'PRIVACY_SUBMITTED_BACKEND_DRIFT',
    'PRIVACY_SUBMITTED_BIND_UNCONFIRMED', 'PRIVACY_SUBMITTED_COMMIT_UNCONFIRMED',
    'PRIVACY_SUBMITTED_FIRST_FAILURE', 'PRIVACY_SUBMITTED_SCOPE_DRIFT', RETENTION_UNCONFIRMED,
}


def require(ok, code):
    if not ok:
        raise ValueError(code)


def guard_body(source):
    prefix = 'CREATE FUNCTION platform_private.commit_privacyrequest()'
    require(source.count(prefix) == 1, 'PRIVACY_SUBMITTED_SCOPE_DRIFT')
    _, separator, definition = source.split(prefix, 1)[1].partition('AS $wa$')
    text = definition.split('$wa$;', 1)[0] if separator else ''
    lines = [index for index, line in enumerate(text.splitlines(), 1) if MESSAGE in line]
    require(len(lines) == 1, 'PRIVACY_SUBMITTED_SCOPE_DRIFT')
    return text, lines[0]


def diagnostic(stderr, body_line):
    header = r'(?:psql:(?:<stdin>|-):[1-9][0-9]{0,5}: )?ERROR:[ \t]+'
    source = rf'CONTEXT:[ \t]+PL/pgSQL function platform_private\.commit_privacyrequest\(\) line {body_line} at RAISE'
    location = r'LOCATION:[ \t]+exec_stmt_raise, pl_exec\.c:[1-9][0-9]{0,5}'
    return (type(stderr) is str and len(stderr) <= 512
            and re.fullmatch(f'{header}P0001: *{MESSAGE}\n{source}\n{location}\n',
                             stderr.replace('\r\n', '\n')) is not None)


def state_difference(before, after, expected):
    if not (type(before) is type(after) is dict and len(before) == len(after) == 42 and before.keys() == after.keys()):
        return False
    for name, current in after.items():
        prior = before[name]
        for value in (prior, current):
            if not (type(value) is dict and set(value) == {'count', 'rows_sha256'}
                    and type(value['count']) is int and value['count'] >= 0 and type(value['rows_sha256']) is str
                    and HEX.fullmatch(value['rows_sha256'])):
                return False
        delta = expected.get(name, 0)
        if current['count'] != prior['count'] + delta:
            return False
        if bool(delta) != (current['rows_sha256'] != prior['rows_sha256']):
            return False
    return set(expected) <= after.keys()


def retain_issuer_grants(instances, columns, count, read, decode):
    ids = tuple(instance['id'] for instance in instances.values())
    require(type(count) is int and count in (1, 2) and len(ids) == len(set(ids)) == count
            and len(columns) == len(set(columns)) == 21, RETENTION_UNCONFIRMED)
    statements = []
    for instance in instances.values():
        values = instance['values']
        fields = ' AND '.join(f'g.{name} IS NOT DISTINCT FROM ({values[name]})' for name in columns)
        statements.append('SELECT (' + fields + ') AS exact,g.issuer_service=session_user::text AS issuer_owned, '
                          'g.revoked_at IS NULL AS revoked_false,g.expires_at>clock_timestamp() AS unexpired '
                          'FROM platform.database_action_grant g WHERE g.id=' + values['id'])
    query = ("SELECT jsonb_build_object('exact_count',count(*),'all_immutable_fields_equal',coalesce(bool_and(exact),false),"
             "'issuer_owned',coalesce(bool_and(issuer_owned),false),'revoked_false',coalesce(bool_and(revoked_false),false),"
             "'unexpired',coalesce(bool_and(unexpired),false)) FROM (" + ' UNION ALL '.join(statements) + ') observed;')
    actual = decode(read('wa_context_issuer', query))
    expected = {'exact_count': count, 'all_immutable_fields_equal': True, 'issuer_owned': True,
                'revoked_false': True, 'unexpired': True}
    require(type(actual) is dict and actual == expected
            and all(type(actual[name]) is type(value) for name, value in expected.items()), RETENTION_UNCONFIRMED)
    return ids, actual


def scope_sql(case):
    request, person = case['request'], case['subject']
    command, evidence = case['command'], case['evidence']
    return f"""WITH p AS (
 SELECT p.*, jsonb_build_object(
   'schema','database-owner-evidence.v1','owner','{OWNER}','model','{MODEL}',
   'primaryKey',jsonb_build_object('id',p.id),'prior',NULL,
   'committed',jsonb_build_object('id',p.id,'userId',p.user_id,'type',p.type,'status',p.status,
       'revision',p.revision::text,'privacyGeneration',p.privacy_generation::text,
       'instructionGeneration',p.instruction_generation::text),'decisionRef','{DECISION}') AS body
 FROM app.privacy_requests p WHERE id='{request}'::uuid
), c AS (
 SELECT * FROM platform.runtime_command_receipt WHERE id='{command}'::uuid
), e AS (
 SELECT * FROM platform.owner_mutation_evidence WHERE id='{evidence}'::uuid
)
SELECT jsonb_build_object(
 'request_count',(SELECT count(*) FROM p), 'command_count',(SELECT count(*) FROM c),
 'evidence_count',(SELECT count(*) FROM e), 'xid',(SELECT mutation_transaction_id FROM p),
 'source_exact',EXISTS (SELECT 1 FROM p WHERE user_id='{person}'::uuid AND type='access'
     AND status='submitted' AND revision=0 AND privacy_generation=0 AND instruction_generation=0
     AND verified_at IS NULL AND due_at IS NULL AND completed_at IS NULL),
 'command_exact',EXISTS (SELECT 1 FROM p,c WHERE c.owner_module_id='{OWNER}' AND c.operation='{ACTION}'
     AND c.subject_scope='{MODEL}:{request}' AND c.semantic_key='{case['semantic_key']}'
     AND c.fingerprint='{case['fingerprint']}' AND c.state='committed' AND c.source_revision=0
     AND c.result_schema_id='{EVIDENCE_SCHEMA}' AND c.result_schema_version='1' AND c.result_body IS NULL
     AND c.result_digest=encode(sha256(convert_to(p.body::text,'UTF8')),'hex')
     AND c.mutation_transaction_id=p.mutation_transaction_id),
 'evidence_exact',EXISTS (SELECT 1 FROM p,c,e WHERE e.command_receipt_id=c.id AND e.owner_module_id='{OWNER}'
     AND e.aggregate_kind='{MODEL}' AND e.aggregate_id=p.id::text AND e.previous_revision IS NULL
     AND e.committed_revision=0 AND e.action='{ACTION}' AND e.decision_ref='{DECISION}'
     AND e.evidence_schema_id='{EVIDENCE_SCHEMA}' AND e.evidence_schema_version='1'
     AND e.evidence_body=p.body AND e.evidence_digest=c.result_digest
     AND e.mutation_transaction_id=p.mutation_transaction_id)
);\n"""


def expected_scope(xid, *, evidence=False):
    return {'request_count': int(xid is not None), 'command_count': int(xid is not None),
            'evidence_count': int(evidence), 'xid': xid, 'source_exact': xid is not None,
            'command_exact': xid is not None, 'evidence_exact': evidence}


def coordinate(owner, prior, recipe, blobs, state, native):
    p = owner.program
    state['operations'] = []
    transport, adapter = prior.child.supports(blobs)
    safe_codes = FAILURES | prior.child.FAILURES | adapter['CLOSED_ERRORS']

    class Evidence:
        value = state

        def save(self):
            p.save()

        def stage(self, stage):
            state['stage'] = stage
            self.save()

        def stop(self, code):
            state.setdefault('first_failure', code if code in safe_codes else 'PRIVACY_SUBMITTED_FIRST_FAILURE')
            self.save()

    def safe(error):
        code = getattr(error, 'code', None) or str(error)
        return code if type(code) is str and code in safe_codes else 'PRIVACY_SUBMITTED_FIRST_FAILURE'

    context = adapter['render_context'](blobs, safe, lambda *values: p.all_secrets.extend(values))
    adapter.update(owner=owner, runtime={'quote': context['quote']}, context=context)

    class Session(transport.BoundedSession, context['Session']):
        pass

    class Cases(adapter['CloudContext'], context['Coordinator']):
        def __init__(self):
            self.owner = owner
            self.evidence = Evidence()
            self.packet = {'finite_caps': {'grant_instances_max': 2}}
            self.instances, self.sequence = {}, 0
            self.columns = context['GRANT_COLUMNS']

        def session(self, role):
            return Session(role, self)

        def uncertain(self, code):
            owner.transport.unknown = owner.docker.remote_unknown = True
            state.setdefault('first_failure', code)
            self.evidence.save()

        def closed(self):
            require(self.raw('postgres', GLOBAL_CLIENTS) == '0', 'PRIVACY_SUBMITTED_CLIENT_CLOSURE_UNCONFIRMED')
            self.record({'stage': 'GLOBAL_CLIENT_CLOSURE', 'zero_other_clients': True})

        def scope(self, case):
            return prior.protocol.strict_json(self.raw('postgres', scope_sql(case)))

        def snapshot(self):
            outcome = prior.protocol.strict_json(self.raw('postgres', blobs[recipe['observer_path']].decode()))
            require(state_difference(outcome, outcome, {}) and sorted(outcome) == recipe['tables'],
                    'PRIVACY_SUBMITTED_STATE_UNCONFIRMED')
            return outcome

        def retain(self, count):
            ids, observed = retain_issuer_grants(self.instances, self.columns, count, self.raw, prior.protocol.strict_json)
            self.record({'stage': 'ISSUER_RETENTION', 'grants_exact': count,
                         'all_21_columns_verified': True, 'observed': observed})
            return ids

        def case(self, case, query, positive):
            need_exit = 0 if positive else 3
            require(query.endswith(FORCE) and not owner.transport.unknown, 'PRIVACY_SUBMITTED_SCOPE_DRIFT')
            self.closed()
            session = self.session('wa_app_runtime')
            try:
                session.begin('read committed')
                backend = session.capture()
                xid = backend['xid']
                instance = self.instances[self.issue(case['grant'], backend)]
                require(session.capture() == backend == instance['backend'], 'PRIVACY_SUBMITTED_BACKEND_DRIFT')
                bound = session.call('SELECT platform_private.bind_request_context(' + context['quote'](instance['secret']) + ');')
                require(bound == ([], True, ''), 'PRIVACY_SUBMITTED_BIND_UNCONFIRMED')
                rows, ack, errors = session.call(query.removesuffix(FORCE) + scope_sql(case))
                require(prior.protocol.acknowledged_observation(rows, ack, errors, expected_scope(xid, evidence=positive)),
                        'PRIVACY_SUBMITTED_PREFIX_UNCONFIRMED')
                self.record({'stage': 'POSITIVE_PREFIX' if positive else 'MISSING_PROOF_PREFIX',
                             'scope': expected_scope(xid, evidence=positive), 'bound_grant_id': instance['id'],
                             'app_pid': backend['pid'], 'issuer_xid': int(instance['values']['mutation_transaction_id'].strip("'")),
                             'separate_issuer_commit_observed': True})
                if positive:
                    require(session.call(FORCE + 'COMMIT;') == ([], True, ''), 'PRIVACY_SUBMITTED_COMMIT_UNCONFIRMED')
                else:
                    rows, ack, errors = session.call(f"SELECT '{MARKER}';\n" + FORCE)
                    require(ack is False and rows == [MARKER] and session.process.poll() == 3
                            and diagnostic(errors, recipe['guard_line']), 'PRIVACY_SUBMITTED_EXPECTED_DENIAL_UNCONFIRMED')
            except BaseException as error:
                state.setdefault('first_failure', safe(error))
                raise
            finally:
                try:
                    exit_code = session.close()
                    require(session.closed is True and exit_code == need_exit, 'PRIVACY_SUBMITTED_CLIENT_CLOSURE_UNCONFIRMED')
                except BaseException as error:
                    self.uncertain(safe(error))
                    raise
            self.closed()
            return xid, instance['id'], exit_code

        def run_cases(self):
            prior.child.Cases.auth(self)
            self.closed()
            unborn = self.snapshot()
            require(all(item['count'] == 0 for item in unborn.values()), 'PRIVACY_SUBMITTED_STATE_UNCONFIRMED')
            self.commit('postgres', blobs[recipe['seed_path']].decode(), 'TRUSTED_IDENTITY_SEED_ONLY')
            self.closed()
            require(p.collect_native(owner.name, 'NATIVE_PRIVACY_SUBMITTED_AFTER', 'privacy-submitted-seeded-native.json') == native,
                    'PRIVACY_SUBMITTED_STATE_UNCONFIRMED')
            seeded = self.snapshot()
            require(state_difference(unborn, seeded, dict.fromkeys(SEED_TABLES, 2)), 'PRIVACY_SUBMITTED_STATE_UNCONFIRMED')
            snapshots = state['table_observations'] = {'unborn': unborn, 'seeded': seeded}
            for leaf in ORDER:
                require(self.scope(recipe['cases'][leaf]) == expected_scope(None), 'PRIVACY_SUBMITTED_STATE_UNCONFIRMED')
            positive_case, negative_case = (recipe['cases'][leaf] for leaf in ORDER)
            xid, grant, exit_code = self.case(positive_case, blobs[recipe['case_paths'][ORDER[0]]].decode(), True)
            require(self.retain(1) == (grant,), 'PRIVACY_SUBMITTED_STATE_UNCONFIRMED')
            self.closed()
            committed = self.snapshot()
            require(state_difference(seeded, committed, dict.fromkeys(WRITE_TABLES | {GRANTS}, 1))
                    and self.scope(positive_case) == expected_scope(xid, evidence=True), 'PRIVACY_SUBMITTED_STATE_UNCONFIRMED')
            snapshots['committed'] = committed
            state['accepted_submitted'] = {'xid': xid, 'grant_id': grant, 'app_exit': exit_code,
                                           'scope': expected_scope(xid, evidence=True)}
            control_xid, control_grant, control_exit = self.case(
                negative_case, blobs[recipe['case_paths'][ORDER[1]]].decode(), False)
            require(self.retain(2) == (grant, control_grant), 'PRIVACY_SUBMITTED_STATE_UNCONFIRMED')
            self.closed()
            denied = self.snapshot()
            require(xid != control_xid and grant != control_grant and state_difference(committed, denied, {GRANTS: 1})
                    and self.scope(positive_case) == expected_scope(xid, evidence=True)
                    and self.scope(negative_case) == expected_scope(None), 'PRIVACY_SUBMITTED_STATE_UNCONFIRMED')
            snapshots['rollback'] = denied
            state['missing_proof'] = {'xid': control_xid, 'grant_id': control_grant, 'app_exit': control_exit,
                                      'sqlstate': 'P0001', 'body_line': recipe['guard_line'],
                                      'body_sha256': recipe['guard_sha256'], 'scope_after': expected_scope(None)}
            self.closed()
            state['client_closure'] = True
            self.evidence.save()

    return Cases().run_cases()
