"""Prepare or operate one independently reviewed submitted PrivacyRequest proof."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import stat
import sys
from types import ModuleType
import uuid

import pglast

import prepare_submitted_only as cases
import proof


HERE = Path(__file__).resolve().parent
REPO_LEAF = 'scripts/sql-review/cloud-privacy-submitted-v1'
PRIOR = 'scripts/sql-review/cloud-consent-context-adversarial-v1'
MODULES = {
    'protocol': '1a99bf6cb960d5dc8de2dd50c07f98cbd25bb2ff7c18ec72e07c95442e33a0d3',
    'prepare': '51e1977e9b0b9c91233213477e1a5a9af027f2a416c824f4d0c521ac6190253e',
    'child': '733941fc1554cdd810b3d56689dee0903eda3f7fa76617eda4d311c6c0aab144',
    'operation': '30ccce8c174f956437143ad5ecf8a9bb3852353be8422c94d0909f5cc01cdd00',
}
MANIFEST = 'draft/draft-manifest.json'
MANIFEST_SHA = '145c956f00da90bda730cd0bbbfa84a9f2617f4c2fb68e6881ca74f54ccdb2cd'
FILES = ('operation.py', 'proof.py', 'prepare_submitted_only.py', 'test_operation.py', 'README.md', MANIFEST,
         'draft/submitted.sql', 'draft/missing-proof.sql')
SCHEMA = 'workinants.cloud-f0-privacy-submitted-owned-operation.v1'
AUTHOR = '/root/recovery_contract'
STAGE = 'PRIVACY_SUBMITTED'
AFTER = 'PRIVACY_SUBMITTED_AFTER'
SOURCE_REVIEW = 'workinants.cloud-f0-privacy-submitted-source-review.v1'
LITERAL_REVIEW = 'workinants.cloud-f0-privacy-submitted-literal-review.v1'
SOURCE_SCOPES = ['exact_source8_and_registered_sh049_only', 'one_submitted_insert_and_missing_proof_rollback',
                 'restricted_app_issuer_and_native_full8_cleanup']
LITERAL_SCOPES = ['exact_live_daemon_image_and_owned_target', 'fresh_absence_and_private_credentials',
                  'exact_app_issuer_observer_full42_and_cleanup']
EXECUTE_FLAG = '--execute-reviewed-cloud-f0-privacy-submitted-v1'


def root_path(override, draft):
    if override is not None:
        proof.require(draft and override.is_absolute() and override.resolve(strict=True) == override,
                      'PRIVACY_SUBMITTED_DRAFT_ROOT')
        return override
    root = HERE.parents[2]
    proof.require(HERE == root / REPO_LEAF, 'PRIVACY_SUBMITTED_COMMITTED_ROOT')
    return root


def pinned(path, digest):
    proof.require(path.resolve(strict=True) == path, 'PRIVACY_SUBMITTED_SOURCE_PATH')
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), 'rb') as stream:
        info = os.fstat(stream.fileno())
        raw = stream.read(128 * 1024 + 1)
    proof.require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and len(raw) == info.st_size <= 128 * 1024
                  and hashlib.sha256(raw).hexdigest() == digest, 'PRIVACY_SUBMITTED_SOURCE_PIN')
    return raw


def prior_owner(root):
    live = {}
    try:
        for name, digest in MODULES.items():
            proof.require(name not in sys.modules, 'PRIVACY_SUBMITTED_MODULE_COLLISION')
            path = root / PRIOR / f'{name}.py'
            raw = pinned(path, digest)
            module = ModuleType(name)
            module.__file__ = str(path)
            live[name] = sys.modules[name] = module
            exec(compile(raw, module.__file__, 'exec', dont_inherit=True), module.__dict__)
    finally:
        for name in live:
            del sys.modules[name]
    return live['operation']


def compose(root, tool, run_id, *, draft):
    prior = prior_owner(root)
    basis, plan, two = prior.mechanism()
    S, P = basis.S, basis.P
    proof.require(pglast.__version__ == 'v7.21' and prior.protocol.uuid4(run_id), 'PRIVACY_SUBMITTED_INPUT')
    _, operation, blobs, inner, manifest, nested, files, archive = plan.compose(tool, run_id, draft=True, root=root)
    proof.require(prior.owning_seam(blobs[S.STEPS]), 'PRIVACY_SUBMITTED_SEAM')
    for name, digest in MODULES.items():
        relative = f'{PRIOR}/{name}.py'
        blobs[relative] = S.pinned(root, relative, digest)
    recipe = S.unique_json(pinned(HERE / MANIFEST, MANIFEST_SHA))
    source, source8, admission, assertion = cases.source_contract(root)
    proof.require(recipe['immutable_migrations'] == source8 and recipe['planned_scope'] == admission
                  and recipe['assertion'] == assertion and recipe['case'] == cases.CASE
                  and set(recipe['cases']) == set(proof.ORDER), 'PRIVACY_SUBMITTED_DRAFT_DRIFT')
    assets = {**recipe['additional_source_hashes'], **recipe['immutable_migrations'],
              prior.TWO_ACCEPTED: prior.TWO_ACCEPTED_SHA,
              prior.child.APP_CHILD: prior.child.APP_CHILD_SHA256,
              prior.recipe.APP_TRANSPORT: prior.recipe.PINS[prior.recipe.APP_TRANSPORT],
              prior.recipe.CONTEXT: prior.recipe.PINS[prior.recipe.CONTEXT],
              **{f'{prior.APP_EVIDENCE}/{name}': digest for name, digest in prior.APP_RAW.items()},
              f'{prior.APP_EVIDENCE}/{prior.APP_CLOSURE}': prior.APP_CLOSURE_SHA256,
              f'{prior.APP_EVIDENCE}/{prior.APP_ACCEPTANCE}': prior.APP_ACCEPTANCE_SHA256}
    for name, digest in assets.items():
        raw = S.pinned(root, name, digest)
        proof.require(name not in blobs or blobs[name] == raw, 'PRIVACY_SUBMITTED_SOURCE_COLLISION')
        blobs[name] = raw
    for leaf in FILES:
        blobs[f'{REPO_LEAF}/{leaf}'] = S.read(HERE / leaf)
    body, body_line = proof.guard_body(source)
    case_paths = {leaf: f'{REPO_LEAF}/draft/{leaf}' for leaf in proof.ORDER}
    for leaf, subject, positive in zip(proof.ORDER, ('8136b2ae-cea6-5c8d-a04e-9bd70784c943',
                    '0c0ba942-ce1f-5fd4-aa1f-466be695de97'), (True, False), strict=True):
        generated = cases.fixture(source, leaf.removesuffix('.sql'), subject, positive)
        query = cases.transaction_body(generated, positive).encode()
        generated['sql_sha256'] = S.sha(query)
        proof.require(query == blobs[case_paths[leaf]] and generated == recipe['cases'][leaf],
                      'PRIVACY_SUBMITTED_DRAFT_DRIFT')
        nodes = pglast.parse_sql(proof.scope_sql(generated))
        proof.require(len(nodes) == 1 and isinstance(nodes[0].stmt, pglast.ast.SelectStmt),
                      'PRIVACY_SUBMITTED_OBSERVER_SCOPE')
    app, app_report = prior.prior_app(blobs, S)
    two_receipt = S.unique_json(blobs[prior.TWO_ACCEPTED])
    actual = two_receipt['actual_evidence']
    proof.require(run_id not in (prior.TWO_RUN, prior.APP_RUN)
                  and operation['daemon'] == app['daemon'] and operation['image'] == app['image']
                  and operation['native_expected_sha256'] == prior.recipe.SHA_CATALOG
                  and actual['immutable_source8_history'] == list(source8.values()) and actual['genuine_applied_rows'] == 2
                  and actual['ledger_columns_fingerprinted'] == 8
                  and two_receipt['decision'] == 'ACCEPT_EXACT_DISPOSABLE_MIGRATION_MACHINERY'
                  and all(operation['target'][leaf] != app['target'][leaf] for leaf in ('container_name', 'volume_name')),
                  'PRIVACY_SUBMITTED_BASIS_UNCONFIRMED')
    directory = P.SCRATCH / f'wa-cloud-f0-privacy-submitted-{run_id}'
    hashes = {name: S.sha(data) for name, data in blobs.items()}
    observer = pglast.parse_sql(blobs[str(cases.TABLE_STATE)].decode())
    invocation = observer[0].stmt.targetList[0].val
    tables = [invocation.args[index].val.sval for index in range(0, len(invocation.args), 2)]
    proof.require(len(observer) == 1 and len(tables) == len(set(tables)) == 42,
                  'PRIVACY_SUBMITTED_OBSERVER_SCOPE')
    recipe.update(guard_line=body_line, guard_sha256=S.sha(body.encode()), case_paths=case_paths, tables=sorted(tables),
                  seed_path=str(cases.SEED), observer_path=str(cases.TABLE_STATE), prior_app_cid=app_report['container_id'])
    operation.update(schema=SCHEMA, status='SOURCE_DRAFT_NOT_RUN' if draft else 'HELD_PENDING_EXACT_PRIVACY_SUBMITTED_REVIEWS',
                     source=None if draft else S.verify_committed(root, blobs), source_pins=hashes,
                     source_aggregate_sha256=S.aggregate(hashes), nested_manifest=P.bind(directory / 'run-manifest.json', nested),
                     archive=P.bind(directory / 'source8.tar', archive), privacy_submitted=recipe,
                     step20_active=False, p0f_qualified=False)
    return (directory, operation, blobs, inner, manifest, nested, files, archive), (prior, basis, plan, two)


def prepare(root, tool, *, draft):
    prepared, (_, basis, _, _) = compose(root, tool, str(uuid.uuid4()), draft=draft)
    directory, packet, _, _, _, nested, files, archive = prepared
    P, S = basis.P, basis.S
    directory.mkdir(mode=0o700)
    P.private_path(directory, file=False)
    for leaf, raw in (('run-manifest.json', nested), ('source8.tar', archive), ('operation.json', S.encode(packet))):
        P.write_new(directory / leaf, raw)
    P.write_source(directory / 'source8', files)
    return {'packet': str(directory / 'operation.json'), 'sha256': S.sha(S.encode(packet)),
            'source_files': len(packet['source_pins']), 'runtime': 'NOT_RUN'}


def read_closed(root, path, *, draft):
    prior_basis, _, _ = prior_owner(root).mechanism()
    P, S = prior_basis.P, prior_basis.S
    P.private_path(path.parent, file=False)
    raw = S.read(P.private_path(path, file=True))
    packet = S.unique_json(raw)
    proof.require(packet['schema'] == SCHEMA and packet['status'] == (
        'SOURCE_DRAFT_NOT_RUN' if draft else 'HELD_PENDING_EXACT_PRIVACY_SUBMITTED_REVIEWS'), 'PRIVACY_SUBMITTED_PACKET_KIND')
    prepared, modules = compose(root, Path(packet['tools']['path']), packet['run_id'], draft=draft)
    directory, expected, _, _, _, nested, files, archive = prepared
    proof.require(path == directory / 'operation.json' and raw == S.encode(expected), 'PRIVACY_SUBMITTED_PACKET_DRIFT')
    modules[2].compare_source8(directory, nested, files, archive)
    return prepared, modules, raw


def bindings(packet, raw, modules):
    prior, _, plan, _ = modules
    return {**plan.review_bindings(packet, raw), 'exact_submitted_draft_sha256': MANIFEST_SHA,
            'missing_proof_guard_sha256': packet['privacy_submitted']['guard_sha256'],
            'prior_app_closure_sha256': prior.APP_CLOSURE_SHA256,
            'case_id': cases.CASE, 'assertion_id': cases.ASSERTION}


def reviews(directory, packet, raw, modules):
    _, basis, _, _ = modules
    details = bindings(packet, raw, modules)
    source, source_hash = basis.P.read_review(directory / 'source-review.json', schema=SOURCE_REVIEW,
                                              bindings=details, scopes=SOURCE_SCOPES)
    literal, literal_hash = basis.P.read_review(directory / 'literal-review.json', schema=LITERAL_REVIEW,
        bindings={**details, 'source_review_sha256': source_hash, 'daemon': packet['daemon'], 'image': packet['image'],
                  'target': packet['target']}, scopes=LITERAL_SCOPES)
    proof.require(source['source_author'] == literal['source_author'] == AUTHOR
                  and source['reviewer'] != AUTHOR and literal['reviewer'] != AUTHOR, 'PRIVACY_SUBMITTED_REVIEW_AUTHOR')
    return {'source': source_hash, 'literal': literal_hash,
            'source_reviewer': source['reviewer'], 'literal_reviewer': literal['reviewer']}


def owner_type(root, modules):
    prior, basis, _, two = modules
    S = basis.S

    class Owner(two.Owner):
        def configure_program(self):
            super().configure_program()
            self.report.update(schema='workinants.cloud-f0-privacy-submitted-run-evidence.v1',
                               privacy_submitted={'status': 'NOT_RUN', 'assertion_promotions': 0})
            p = self.program
            _, transport = prior.child.supports(self.blobs)
            p.SAFE_FAILURE_STAGES |= {STAGE, f'NATIVE_{AFTER}', f'LEDGER_{AFTER}', 'LEDGER_FINGERPRINT_privacy-submitted-after'}
            p.SAFE_FAILURE_CODES |= proof.FAILURES | prior.child.FAILURES | transport['CLOSED_ERRORS'] | {
                'PRIVACY_SUBMITTED_BASIS_UNCONFIRMED', 'PRIVACY_SUBMITTED_LEDGER_DRIFT',
            }
            original = p.event

            def observe(stage, status, **safe):
                original(stage, status, **safe)
                if (stage, status) == prior.SEAM:
                    self.report['stage'] = STAGE
                    p.save()
                    try:
                        self.run_privacy_submitted()
                    except BaseException:
                        self.report['privacy_submitted']['status'] = 'STOPPED_OR_UNCONFIRMED'
                        raise

            p.event = observe

        def artifact(self, leaf):
            p = self.program
            return S.unique_json(p.closed_bytes(p.OUT / leaf, origin=p.STATE['origins'][leaf])[0])

        def run_privacy_submitted(self):
            p = self.program
            state = self.report['privacy_submitted']
            receipt = self.report['migration_results']
            cid, recipe = self.resources.cid, self.operation['privacy_submitted']
            proof.require(state['status'] == 'NOT_RUN' and not self.transport.unknown
                          and type(cid) is str and re.fullmatch(r'[0-9a-f]{64}', cid) and cid != recipe['prior_app_cid']
                          and all(p.STATE.get(key) is True for key in ('first_deploy_closed_success', 'finalization_verified',
                                                                       'two_applied_verified', 'activated'))
                          and self.report['targets'][self.name]['finalization'] == 'PASS'
                          and [item['operation'] for item in receipt] == ['deploy', 'status', 'deploy']
                          and receipt[-1]['no_pending_message_observed'] is True
                          and all(item['exit_code'] == 0 and item['container_id'] == cid
                                  and item['run_id'] == self.operation['run_id'] and item['packet_sha256'] == S.sha(self.raw)
                                  for item in receipt) and prior.native_proof(self.report['native_results']),
                          'PRIVACY_SUBMITTED_BASIS_UNCONFIRMED')
            actual = self.observed_target()
            proof.require(actual['container_id'] == cid and actual['volume_created_at'] == self.resources.volume_birth,
                          'PRIVACY_SUBMITTED_BASIS_UNCONFIRMED')
            native = self.artifact('noop-native-before.json')
            before_ledger = self.artifact('noop-ledger-observation.json')
            before_fingerprints = self.artifact('initial-after-noop-fingerprints.json')
            proof.require(p.digest(native) == self.report['native_results']['noop']['native_sha256'],
                          'PRIVACY_SUBMITTED_BASIS_UNCONFIRMED')
            state.update(status='IN_PROGRESS', cid=cid, volume_created_at=self.resources.volume_birth)
            proof.coordinate(self, prior, recipe, self.blobs, state, native)
            proof.require(not self.transport.unknown and state.get('client_closure') is True,
                          'PRIVACY_SUBMITTED_CLIENT_CLOSURE_UNCONFIRMED')
            after_native = p.collect_native(self.name, f'NATIVE_{AFTER}', 'privacy-submitted-native-after.json')
            registration, after_ledger = p.ledger_observation(receipt[0], AFTER)
            final_native = p.collect_native(self.name, f'NATIVE_{AFTER}', 'privacy-submitted-native-after-ledger.json')
            result_ledger, ledger_evidence = p.compare_ledger(registration, after_ledger, final_native)
            after_fingerprints = p.fingerprints('privacy-submitted-after')
            full8 = p.CATALOG['two'].compare_noop(before_fingerprints, after_fingerprints)
            proof.require(native == after_native == final_native and before_ledger == after_ledger
                          and len(result_ledger['checks']) == 22 and full8['all_eight_columns_unchanged'] is True,
                          'PRIVACY_SUBMITTED_LEDGER_DRIFT')
            state.update(status=proof.PASS, full8=full8, native_sha256=p.digest(final_native),
                         ledger=p.write_safe('privacy-submitted-after-ledger-evidence.json', ledger_evidence))
            p.event(STAGE, proof.PASS)

        def postchecks(self):
            prepared, actual, raw = read_closed(root, self.directory / 'operation.json', draft=False)
            proof.require(raw == self.raw and prepared[1] == self.operation
                          and reviews(self.directory, self.operation, self.raw, actual) == self.reviews,
                          'PRIVACY_SUBMITTED_PACKET_DRIFT')
            self.report['immutable_source_postcheck'] = 'PASS'
            if self.transport.unknown:
                self.report['postcheck_remote_uncertainty_retained'] = True
            if self.report['status'] == 'PASS_MACHINERY_SUBSET_ONLY':
                proof.require(not self.transport.unknown and self.report['privacy_submitted']['status'] == proof.PASS,
                              'PRIVACY_SUBMITTED_CLIENT_CLOSURE_UNCONFIRMED')

    Owner.root = root
    return Owner


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest='action', required=True)
    for action in ('prepare', 'verify', 'execute'):
        command = sub.add_parser(action)
        command.add_argument('--tool-archive' if action == 'prepare' else '--packet', type=Path, required=True)
        if action == 'execute':
            command.add_argument(EXECUTE_FLAG, dest='approved', action='store_true')
        else:
            command.add_argument('--draft', action='store_true')
            command.add_argument('--draft-checkout', type=Path)
    args = cli.parse_args(argv)
    try:
        draft = getattr(args, 'draft', False)
        root = root_path(getattr(args, 'draft_checkout', None), draft)
        if args.action == 'prepare':
            print(json.dumps(prepare(root, args.tool_archive, draft=draft)))
            return 0
        proof.require(args.action == 'verify' or args.approved, 'PRIVACY_SUBMITTED_EXPLICIT_REVIEWED_EXECUTION_REQUIRED')
        prepared, modules, raw = read_closed(root, args.packet, draft=draft)
        if args.action == 'verify':
            print(json.dumps({'state': 'HELD_VERIFIED', 'runtime': 'NOT_RUN', 'sha256': cases.sha(raw)}))
            return 0
        directory, packet = prepared[:2]
        approved = reviews(directory, packet, raw, modules)
        _, basis, _, two = modules
        os.umask(0o077)
        basis.P.write_new(directory / 'attempt.json', basis.S.encode({'run_id': packet['run_id'],
                                                                     'packet_sha256': cases.sha(raw), 'reviews': approved}))
        signal.signal(signal.SIGHUP, two.interrupt)
        signal.signal(signal.SIGTERM, two.interrupt)
        return owner_type(root, modules)(prepared, raw, approved).run()
    except BaseException as error:
        code = getattr(error, 'code', None) or str(error)
        print(json.dumps({'status': 'HELD_OR_STOPPED', 'code': code if type(code) is str
                          and re.fullmatch(r'[A-Z0-9_]{1,100}', code) else 'PRIVACY_SUBMITTED_OWNER_UNCONFIRMED'}))
        return 1


if __name__ == '__main__':
    sys.exit(main())
