"""Exercise the finite compiled Track adapter on the existing three-history owner."""

from pathlib import PurePosixPath
import re

import business_driver as driver
import business_proof as proof


REMOTE = '/run/wa-f0-retained-track'
NODE = '/run/wa-f0-tools/node/bin/node'
ENTRY = 'retained-track-child.mjs'
SCHEMA = 'workinants.p0d-track-retained-compiled-node.v1'
PHASES = ('COMMIT', 'REPLAY')
STAGE = 'TRACK_COMPILED_WORKER'
COPY = ('umask 022; set -C; /bin/cat > "$1"; /bin/chmod 0444 "$1"; '
        'test "$(/usr/bin/stat -c \'%u:%g:%a:%h\' -- "$1")" = 0:0:444:1')


def copy_runtime(owner, files):
    """Install only the verified bundle in the owned container's read-only file entries."""
    cid = owner.resources.cid
    exec_here = owner.exact_container_exec
    contents = {f'{REMOTE}/{leaf}': raw for leaf, raw in files.items()}
    dirs = {str(parent) for path in contents for parent in PurePosixPath(path).parents
            if str(parent) not in ('/', '/run')}
    for path in sorted(dirs, key=lambda item: (item.count('/'), item)):
        exec_here('--user', '0', cid, '/usr/bin/mkdir', '-m', '0755', '--', path)
    for path in sorted(contents):
        exec_here('-i', '--user', '0', cid, '/bin/sh', '-ceu', COPY, 'wa-copy-retained-track', path, input=contents[path])
    readback = exec_here('--user', '0', cid, '/usr/bin/sha256sum', '--', *sorted(contents))
    expected = ''.join(f'{proof.sha(contents[path])}  {path}\n' for path in sorted(contents)).encode()
    proof.need(readback.stdout == expected and not readback.stderr, 'TRACK_COMPILED_RUNTIME_READBACK')
    return {name: proof.sha(raw) for name, raw in files.items()}


def milliseconds(expression):
    return f'floor(extract(epoch FROM {expression})*1000)::bigint'


def live_clock(scope, item, lease):
    work = item['ids']['work']
    proof.need(proof.canonical_uuid(work) and proof.HASH.fullmatch(lease), 'TRACK_COMPILED_TUPLE_FORMAT')
    holder_hash = proof.sha(bytes.fromhex(lease))
    sql = f"""WITH clock AS MATERIALIZED (SELECT clock_timestamp() AS t)
SELECT jsonb_build_object('server_ms',{milliseconds('clock.t')},
  'lease_ms',{milliseconds('w.lease_expires_at')})
FROM platform.runtime_work_item w CROSS JOIN clock
WHERE w.id='{work}'::uuid AND w.state='leased' AND w.fence=1 AND w.attempt_count=1
  AND w.lease_token_hash='{holder_hash}' AND w.lease_expires_at>clock.t;"""
    scope.global_closure()
    value = proof.unique_json(scope.raw('postgres', proof.read_only(sql)))
    scope.global_closure()
    proof.need(type(value) is dict and set(value) == {'server_ms', 'lease_ms'}
               and all(type(value[key]) is int and 10**12 <= value[key] < 10**13 for key in value)
               and 1 <= value['lease_ms'] - value['server_ms'] <= 300003, 'TRACK_COMPILED_LIVE_CLOCK')
    return value


def read_node(reply, case, phase, clock, receipt, protected):
    raw = reply.stdout
    proof.need(reply.returncode in (0, 1) and reply.stderr == b'' and 0 < len(raw) <= 2048 and raw.isascii()
               and not any(secret.encode() in raw for secret in protected), 'TRACK_COMPILED_CHILD_RECEIPT')
    value = proof.unique_json(raw)
    shared = {'schema': SCHEMA, 'phase': phase, 'case': case, 'pools_closed': True}
    if reply.returncode == 1:
        proof.need(type(value) is dict and set(value) == {*shared, 'status', 'code', 'app_status', 'outcome_unconfirmed'}
                   and value['schema'] == SCHEMA and value['status'] == 'STOPPED'
                   and type(value['pools_closed']) is bool and type(value['outcome_unconfirmed']) is bool
                   and (value['phase'], value['case']) in ((phase, case), (None, None))
                   and value['app_status'] in (None, 'already_enrolled', 'replay', 'denied', 'unavailable', 'rolled_back', 'unconfirmed')
                   and (value['outcome_unconfirmed'] or (value['app_status'] is None and value['pools_closed']))
                   and type(value['code']) is str and re.fullmatch('[A-Z0-9_]{1,70}', value['code']),
                   'TRACK_COMPILED_CHILD_RECEIPT')
        return value

    expected = {**shared, 'status': 'PASS', 'outcome': 'already_enrolled' if phase == 'COMMIT' else 'replay',
                'lease': {'fence': '1', 'expiresAtMs': clock['lease_ms']},
                'grant_expires_at_ms': clock['server_ms'] + 120000,
                'result': {'outcome': 'already_enrolled', 'selectionRevision': '0', 'receipt': receipt}}
    proof.need(type(value) is dict and set(value) == {*expected, 'runtime', 'issuer'}
               and all(value[key] == item for key, item in expected.items()),
               'TRACK_COMPILED_CHILD_RECEIPT')
    for name, extras in (('runtime', set()), ('issuer', {'grant_id'})):
        bound = value[name]
        proof.need(type(bound) is dict and set(bound) == {'pid', 'xid', 'terminal'} | extras
                   and type(bound['pid']) is int and 0 < bound['pid'] < 2**31
                   and type(bound['xid']) is str and proof.XID.fullmatch(bound['xid'])
                   and bound['terminal'] == 'commit', 'TRACK_COMPILED_CHILD_TUPLES')
    proof.need(proof.canonical_uuid(value['issuer']['grant_id'])
               and all(value['issuer'][key] != value['runtime'][key] for key in ('pid', 'xid')),
               'TRACK_COMPILED_CHILD_TUPLES')
    return value


def grant_observation(scope, template, child, clock):
    """Independently check the appended grant and the exact preserved set of other grants."""
    grant_id = child['issuer']['grant_id']
    quote = lambda value: "'" + value.replace("'", "''") + "'"
    strings = {'issuer_service': 'wa_context_issuer', 'database_login_role': 'wa_worker',
               'owner_module_id': template['owner_module_id'], 'action': template['action'],
               'purpose': template['purpose'], 'target_kind': template['target_kind'], 'target_id': template['target_id'],
               'service_principal': template['service_principal'], 'policy_version': template['policy_version'],
               'transaction_id': child['runtime']['xid'], 'mutation_transaction_id': child['issuer']['xid']}
    checks = ' AND '.join(f'g.{name}={quote(value)}' for name, value in strings.items())
    fields = ','.join(quote(field) for field in template['allowed_fields'])
    sql = f"""SELECT jsonb_build_object(
 'bound', (SELECT count(*)=1 FROM platform.database_action_grant g WHERE g.id='{grant_id}'::uuid
   AND {checks} AND g.principal_user_id IS NULL AND g.revoked_at IS NULL
   AND g.source_generation=1 AND g.security_generation=0 AND g.backend_pid={child['runtime']['pid']}
   AND g.allowed_fields=ARRAY[{fields}]::text[] AND g.token_hash ~ '^[a-f0-9]{{64}}$'
   AND {milliseconds('g.expires_at')}={child['grant_expires_at_ms']}
   AND {milliseconds('g.created_at')}>={clock['server_ms']} AND g.expires_at>g.created_at),
 'other_grants', (SELECT jsonb_build_object('count',count(*),'rows_sha256',encode(sha256(convert_to(
   coalesce(jsonb_agg(to_jsonb(g) ORDER BY to_jsonb(g)::text COLLATE "C"),'[]'::jsonb)::text,'UTF8')),'hex'))
   FROM platform.database_action_grant g WHERE g.id<>'{grant_id}'::uuid));"""
    value = proof.unique_json(scope.raw('postgres', proof.read_only(sql)))
    proof.need(type(value) is dict and set(value) == {'bound', 'other_grants'} and value['bound'] is True,
               'TRACK_COMPILED_EXACT_ISSUER_GRANT')
    proof.count_hash(value['other_grants'])
    scope.global_closure()
    return value


def coordinator(owner, original):
    class CompiledCoordinator(type(original)):
        def __init__(self):
            super().__init__()
            self.compiled = {}

        def retained(self, case, lease, phase, prior_state):
            proof.need(case in proof.CASES and phase in PHASES and lease == self.leases.get(case),
                       'TRACK_COMPILED_FIXED_INVOCATION')
            phases = self.compiled.setdefault(case, {})
            proof.need(tuple(phases) == PHASES[:PHASES.index(phase)], 'TRACK_COMPILED_FIXED_INVOCATION')
            item = self.spec_item(case)
            clock = live_clock(self, item, lease)
            if phase == 'REPLAY':
                proof.need(clock['lease_ms'] == phases['COMMIT']['node']['lease']['expiresAtMs'],
                           'TRACK_COMPILED_SAME_LEASE_REQUIRED')
            self.identity()
            owner.report['stage'] = STAGE
            name = f'{case}-{phase.lower()}'
            record = {'clock_before': clock, 'lease_fence': 1, 'status': 'IN_PROGRESS'}
            owner.report['compiled_track']['invocations'][name] = record
            proof.need(owner.program.best_effort_save() is True, 'TRACK_COMPILED_EVIDENCE_WRITE')
            passwords = owner.program.passwords[owner.name]
            secret_input = {'worker': passwords['wa_worker'], 'issuer': passwords['wa_context_issuer']}
            proof.need(len(set(secret_input.values()) | {lease}) == 3, 'TRACK_COMPILED_FIXED_INVOCATION')
            payload = proof.canonical({'phase': phase, 'case': case, **secret_input, 'serverMs': clock['server_ms'],
                                       'lease': {'token': lease, 'fence': '1', 'expiresAtMs': clock['lease_ms']}}) + b'\n'
            try:
                reply = owner.exact_container_exec('-i', '--user', '65534:65534', owner.resources.cid,
                                                   '/usr/bin/env', '-i', NODE, f'{REMOTE}/{ENTRY}',
                                                   input=payload, timeout=30, allow_fail=True)
                node = read_node(reply, case, phase, clock, item['ids']['enrollment'], owner.program.all_secrets)
            except BaseException:
                owner.transport.unknown = owner.docker.remote_unknown = True
                raise
            record['node'] = node
            if node['status'] == 'STOPPED':
                record['status'] = 'STOPPED'
                if node['outcome_unconfirmed'] or not node['pools_closed']:
                    owner.transport.unknown = owner.docker.remote_unknown = True
                proof.need(owner.program.best_effort_save() is True, 'TRACK_COMPILED_EVIDENCE_WRITE')
                raise proof.Held('TRACK_COMPILED_CHILD_STOPPED')
            proof.need(owner.program.best_effort_save() is True, 'TRACK_COMPILED_EVIDENCE_WRITE')
            self.global_closure()
            record['clock_after'] = live_clock(self, item, lease)
            proof.need(record['clock_after']['lease_ms'] == clock['lease_ms']
                       and record['clock_after']['server_ms'] >= clock['server_ms'], 'TRACK_COMPILED_SAME_LEASE_REQUIRED')
            observed = grant_observation(self, item['grants']['retained-effect'], node, clock)
            proof.exact(observed['other_grants'], prior_state[proof.GRANT_TABLE], 'TRACK_COMPILED_PRIOR_GRANTS_DRIFT')
            record.update(status='PASS', grant=observed, all_backends_closed=True)
            phases[phase] = record
            self.identity()
            proof.need(owner.program.best_effort_save() is True, 'TRACK_COMPILED_EVIDENCE_WRITE')
            return node

        def spec_item(self, case):
            return owner.business_spec['cases'][case]

        def retain_all_grants(self, actual_ids):
            self.global_closure()
            raw_ids = {item['id'] for item in self.instances.values()}
            compiled = [run['node']['issuer']['grant_id'] for case in proof.CASES for run in self.compiled[case].values()]
            proof.need(len(raw_ids) == 6 and len(compiled) == 4 and len(actual_ids) == 10
                       and actual_ids == raw_ids | set(compiled), 'TRACK_COMPILED_ALL_GRANTS')
            self.retention(list(self.instances), unexpired=False)
            self.global_closure()

    return CompiledCoordinator()


class CompiledDriver(driver.Driver):
    def restricted(self, case, step, lease=None, fence=None):
        if step != 'retained-effect':
            return super().restricted(case, step, lease, fence)
        proof.need(fence == 1, 'TRACK_COMPILED_SAME_LEASE_REQUIRED')
        node = self.ops.retained(case, lease, 'COMMIT', self.current)
        grant_id = node['issuer']['grant_id']
        proof.need(grant_id not in self.grants, 'TRACK_COMPILED_ALL_GRANTS')
        self.grants.add(grant_id)
        return {'xid': node['runtime']['xid'], 'grant_id': grant_id}

    def one(self, case):
        super().one(case)
        before = self.current
        first = self.ops.compiled[case]['COMMIT']['node']
        replay = self.ops.retained(case, self.ops.leases[case], 'REPLAY', before)
        grant_id = replay['issuer']['grant_id']
        proof.need(grant_id not in self.grants and replay['runtime']['xid'] != first['runtime']['xid'],
                   'TRACK_COMPILED_FRESH_REPLAY_TRANSACTION')
        proof.exact(replay['result'], first['result'], 'TRACK_COMPILED_ORIGINAL_RESULT_REQUIRED')
        self.grants.add(grant_id)
        after = proof.full_state(self.observer(case + '/replay-full42', proof.read_only(self.sql('complete-state-observe'))),
                                 self.tables)
        proof.need(after[proof.GRANT_TABLE]['count'] == before[proof.GRANT_TABLE]['count'] + 1
                   and after[proof.GRANT_TABLE]['rows_sha256'] != before[proof.GRANT_TABLE]['rows_sha256'],
                   'TRACK_COMPILED_REPLAY_ISSUER_APPEND')
        proof.exact({key: value for key, value in after.items() if key != proof.GRANT_TABLE},
                    {key: value for key, value in before.items() if key != proof.GRANT_TABLE}, 'TRACK_COMPILED_REPLAY_BUSINESS_DRIFT')
        self.current = after
        self.results[-1]['same_live_lease_replay'] = {'original_result': replay['result'], 'business_tables_equal': 41,
                                                     'issuer_grants_added': 1, 'full42_after': after}

    def run(self):
        self.current = self.state('pre-fixture-empty-full42')
        proof.need(all(row['count'] == 0 for row in self.current.values()), 'TRACK_FRESH_BUSINESS_DATA_REQUIRED')
        self.fixture()
        self.ops.identity_bootstrap(self.sql('identity-bootstrap'))
        self.changed('identity-bootstrap', 'identity-bootstrap/full42')
        for case in proof.CASES:
            self.one(case)
        for case in proof.CASES:
            self.specific(case, 'after-retained-observe', final=True)
        self.ops.retain_all_grants(self.grants)
        expected = proof.final_counts(self.tables)
        expected[proof.GRANT_TABLE] += 2
        proof.exact({name: row['count'] for name, row in self.current.items()}, expected, 'TRACK_COMPILED_FINAL_COUNTS')
        return {'identity': self.identity, 'results': self.results, 'issued_grants': 10, 'complete_tables': 42,
                'final_full42_sha256': proof.sha(proof.canonical(self.current)), 'assertion_promotions': 0,
                'compiled_transactions': self.ops.compiled}, self.current
