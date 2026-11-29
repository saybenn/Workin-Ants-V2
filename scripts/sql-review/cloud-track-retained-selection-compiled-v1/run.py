"""Prepare a reviewed, isolated PostgreSQL proof of compiled Track retention and replay."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
from types import FunctionType, SimpleNamespace
import uuid


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / 'cloud-track-retained-selection-owned-v1'))
try:
    import owned_operation as previous
    import business_proof as proof
finally:
    sys.path.pop(0)

import retained_runtime as runtime


PREFIX = 'wa-cloud-f0-track-retained-selection-compiled-'
SCHEMA = 'workinants.cloud-f0-track-retained-selection-compiled-operation.v1'
SOURCE_SCHEMA = 'workinants.cloud-f0-track-retained-selection-compiled-source-review.v1'
LITERAL_SCHEMA = 'workinants.cloud-f0-track-retained-selection-compiled-literal-review.v1'
RUN_SCHEMA = 'workinants.cloud-f0-track-retained-selection-compiled-run-evidence.v1'
RESULT_SCHEMA = 'workinants.cloud-f0-track-retained-selection-compiled-result.v1'
PASS = 'PASS_TWO_COMPILED_TRACK_RETENTIONS_AND_LIVE_REPLAYS_ONLY'
DRAFT = 'HELD_DRAFT_NO_EXECUTION_AUTHORITY'
COMMITTED = 'HELD_COMMITTED_PENDING_EXACT_COMPILED_REVIEW'
EXECUTE = '--execute-reviewed-cloud-f0-track-retained-selection-compiled-v1'
EVIDENCE = ROOT / 'context/reconciliation/cloud-phase0-evidence/2026-11-27'
MACHINERY = EVIDENCE / 'track-e067ba41/acceptance.json'
MACHINERY_SHA = 'fb5cf480938d978c845ea61e3fb7c021d8077c6869e391ced018b970377a1404'
PRIOR = EVIDENCE / 'track-business-005ce121/acceptance.json'
PRIOR_SHA = '5cccb5f32763933ffb6b33474c233fb7de14d69606ffa2c98f4dc2de8468fd9b'
SOURCE_SCOPES = ['three_history_and_candidate_provenance', 'finite_compiled_known_selection_and_immutable_v4_grants',
                 'compiled_result_and_same_lease_readback', 'separate_issuer_append_and_42_table_comparisons',
                 'owned_transport_failure_and_exact_cleanup']
LITERAL_SCOPES = ['published_source_and_exact_runtime_bytes', 'fresh_isolated_daemon_image_and_resources',
                  'two_synthetic_known_cases_ten_grants', 'deferred_checks_native_full8_and_exact_cleanup']
EMITTER = 'scripts/sql-review/cloud-p0d-known-work-v1/child/emit.cjs.txt'
EMITTER_SHA = '3eba3b6b3dce407f2a881dd2597adb582984cb2c78c1ec60e98a4cbc7600e136'
COMPILER = 'node_modules/typescript/lib/typescript.js'
COMPILER_SHA = '3ae902c92cc44dace175c0e69e13a4b0899f6983c6121d76b9ab8dd5795e7675'
NODE_SHA = 'e32e2d16081cf644f88392934288086e7662529d0d43277c34f7aad2207cfafb'
FEATURE = 'features/track_subscription_entitlement'
CANDIDATE = ('application/retain-default-free-track-selection.ts', 'infrastructure/retained-selection-repository.ts',
             'infrastructure/retained-selection-scope.ts')
SHARED = {
    f'{FEATURE}/infrastructure/track-enrollment-repository.ts': 'a57c9eb2ab4ffbcab83958b9286e68bf6703e789a288fff5232e3ae3c5c9433c',
    f'{FEATURE}/infrastructure/track-enrollment-scope.ts': 'd728844f42a710655cd2a95b123c8ef25655f2a00d84ffacffc5be1c8eccbf43',
    'server/platform/persistence/owner-transaction.ts': 'fb94f8843d89d33bd3025eab49aeed498101efd392983f76b3db2b6b4fca2c84',
    'server/platform/runtime/command-receipts.ts': '0c2e6942de322b32375f4ec4bc588cc19785f0d8c72c66ae55fc28aac8117d1d',
}
PACKAGE = ('run.py', 'retained_runtime.py', 'test_run.py', 'README.md', f'{runtime.ENTRY}.txt',
           *(f'adapter/{name}.txt' for name in CANDIDATE))


def prior_business():
    name = PRIOR.relative_to(ROOT).as_posix()
    raw = proof.path_hash(PRIOR, PRIOR_SHA)
    value = proof.unique_json(raw)
    closure_name = 'independent-closure.json'
    required = {'operation.json', 'operation-exit.json', 'evidence/run-evidence.json',
                'evidence/track-retained-selection-business-results.json', closure_name}
    files = value['evidence_sha256']
    proof.need(set(files) == required and value['decision'] == 'ACCEPT_TWO_SYNTHETIC_EXISTING_SELECTIONS_RETAINED'
               and value['posture'] == 'D' and value['operator_exit_code'] == 0
               and value['independent_closure_sha256'] == files[closure_name], 'TRACK_COMPILED_PRIOR_BUSINESS_REQUIRED')
    prefix = PRIOR.parent.relative_to(ROOT).as_posix()
    previous_files = {leaf: proof.path_hash(PRIOR.parent / leaf, digest) for leaf, digest in files.items()}
    old, closed = (proof.unique_json(previous_files[leaf]) for leaf in ('operation.json', closure_name))
    proof.need(closed['decision'] == 'EXACT_TRACK_TWO_RETAINED_SELECTIONS_AND_CLEANUP_VERIFIED'
               and closed['run_id'] == old['run_id'] == value['run_id']
               and all(check is True for check in closed['cleanup_verified'].values()), 'TRACK_COMPILED_PRIOR_BUSINESS_REQUIRED')
    return {name: raw, **{f'{prefix}/{leaf}': data for leaf, data in previous_files.items()}}, old, closed


def fixture(material):
    spec, files, _, _ = material
    cases = {}
    for case in proof.CASES:
        item = spec['cases'][case]
        ids, source = item['ids'], item['source_ids']
        template = item['grants']['retained-effect']
        fields = template['allowed_fields']
        plan = f"TrackPlan/{ids['plan']}"
        creation = set(re.findall(r'"sourceCreationReceipt":"([a-f0-9-]{36})"', files[f'{case}/source-customer.sql'].decode()))
        versions = [value.removeprefix(f'{plan}/version/') for value in fields if value.startswith(f'{plan}/version/')]
        digests = [value.removeprefix(f'{plan}/contentHash/') for value in fields if value.startswith(f'{plan}/contentHash/')]
        proof.need(len(creation) == len(versions) == len(digests) == 1 and len(fields) == 181
                   and all(proof.canonical_uuid(value) for value in creation)
                   and proof.HASH.fullmatch(digests[0]), 'TRACK_COMPILED_EXACT_FIXTURE')
        cases[case] = {
            'context': {'principal': {'servicePrincipal': template['service_principal']},
                        'policyVersion': template['policy_version'], 'securityGeneration': template['security_generation'],
                        'allowedFields': fields},
            'input': {'lease': {'workId': ids['work']},
                      'customer': {'variant': 'customer_buyer_profile.authority_facts.v1', 'sourceToken': '0',
                                   'customerProfileId': source['CustomerProfile'], 'userId': source['user'], 'lifecycle': 'active'},
                      'source': {'outboxId': source['free'], 'creationReceiptId': next(iter(creation)), 'privacyGeneration': '0'},
                      'selection': {'id': ids['selection'], 'revision': '0', 'subscriptionId': ids['subscription'],
                                    'subscriptionRevision': '0', 'planId': ids['plan'], 'planRevision': '0',
                                    'planVersion': versions[0], 'planContentHash': digests[0],
                                    'billingModel': 'free' if case == 'retained-free' else 'subscription',
                                    'provider': item['provider_category']},
                      'rows': {key: ids[key] for key in ('command', 'effect', 'inbox', 'enrollment', 'attempt')},
                      'attemptReasonCode': 'synthetic-worker-control-enrolled'},
        }
    return proof.canonical({'cases': cases}) + b'\n'


def compile_bundle(S, P, node, blobs, material):
    proof.need(node.is_absolute() and node.resolve(strict=True) == node and node.is_file()
               and node.stat().st_size == 126879696 and S.sha(S.read(node, 128 * 1024 * 1024)) == NODE_SHA,
               'TRACK_COMPILED_PINNED_EMITTER_NODE')
    source = {path: path for path in SHARED}
    source.update({(HERE / 'adapter' / f'{name}.txt').relative_to(ROOT).as_posix(): f'{FEATURE}/{name}' for name in CANDIDATE})
    inputs = json.dumps({'source': source, 'compiler': {'sha256': COMPILER_SHA}})
    compiler = S.pinned(ROOT, COMPILER, COMPILER_SHA)
    with tempfile.TemporaryDirectory(dir=P.SCRATCH, prefix='wa-retained-emit-') as folder:
        directory = Path(folder)
        P.write_source(directory / 'input', {COMPILER: compiler, **{name: blobs[name] for name in source}})
        P.write_new(directory / 'emit.cjs', blobs[EMITTER])
        command = [str(node), str(directory / 'emit.cjs'), str(directory / 'input'), str(directory / 'compiled'), inputs]
        result = subprocess.run(command, check=True, capture_output=True, timeout=30,
                                env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C'})
        metadata = proof.unique_json(result.stdout)
        files = metadata['files']
        proof.need(not result.stderr and metadata['version'] == '5.9.3' and metadata['compiler_sha256'] == COMPILER_SHA
                   and set(files) == {'package.json', *(name[:-3] + '.js' for name in source.values())},
                   'TRACK_COMPILED_CLOSED_EMIT')
        bundle = {}
        for name, entry in files.items():
            raw = S.read(directory / 'compiled' / name, 1024 * 1024)
            proof.need(entry == {'bytes': len(raw), 'sha256': S.sha(raw)}, 'TRACK_COMPILED_CLOSED_EMIT')
            bundle[f'compiled/{name}'] = raw
    bundle[runtime.ENTRY] = blobs[(HERE / f'{runtime.ENTRY}.txt').relative_to(ROOT).as_posix()]
    bundle['fixture.json'] = fixture(material)
    return bundle


def compose(archive, node, run_id, *, draft):
    proof.need(str(uuid.UUID(run_id)) == run_id and uuid.UUID(run_id).version == 4, 'TRACK_COMPILED_RUN_ID')
    prior_blobs, prior, closed = prior_business()
    old, track, two, steps, native, material, recipe = previous.compose(
        archive, run_id, draft=True, prior_path=MACHINERY, prior_sha=MACHINERY_SHA)
    _, operation, blobs, inner, manifest, nested, sources, source_archive = old
    S, P = track.S, track.P
    previous_package = f'{previous.INSTALLED}/'
    proof.need(all(prior['source_pins'].get(path) == proof.sha(raw) for path, raw in blobs.items() if path.startswith(previous_package))
               and all(operation[key] == prior[key] for key in ('daemon', 'image', 'ledger_expected'))
               and closed['run_id'] != run_id, 'TRACK_COMPILED_PRIOR_BUSINESS_SOURCE_DRIFT')
    additions = {**prior_blobs, EMITTER: proof.path_hash(ROOT / EMITTER, EMITTER_SHA),
                 **{path: proof.path_hash(ROOT / path, digest) for path, digest in SHARED.items()},
                 **{(HERE / name).relative_to(ROOT).as_posix(): S.read(HERE / name) for name in PACKAGE}}
    proof.need(all(name not in blobs or blobs[name] == raw for name, raw in additions.items()), 'TRACK_COMPILED_SOURCE_COLLISION')
    blobs = {**blobs, **additions}
    bundle = compile_bundle(S, P, node, blobs, material)
    pins = {name: S.sha(raw) for name, raw in blobs.items()}
    directory = P.SCRATCH / f'{PREFIX}{run_id}'
    tools = manifest['tools']['files_sha256']
    driver_files = {name: digest for name, digest in tools.items() if name.startswith('node_modules/postgres/')}
    proof.need(tools['node/bin/node'] == NODE_SHA and len(driver_files) == 37, 'TRACK_COMPILED_PINNED_DRIVER')
    operation.update(schema=SCHEMA, status=DRAFT if draft else COMMITTED, source=None if draft else S.verify_committed(ROOT, blobs),
                     source_pins=pins, source_aggregate_sha256=S.aggregate(pins),
                     nested_manifest=P.bind(directory / 'run-manifest.json', nested),
                     archive=P.bind(directory / 'source9.tar', source_archive),
                     compiled_track={'predecessor_sha256': PRIOR_SHA, 'predecessor_run_id': closed['run_id'],
                                     'predecessor_container_id': closed['container_id'], 'node_tool': str(node),
                                     'node_sha256': NODE_SHA, 'driver_sha256': S.aggregate(driver_files),
                                     'runtime_files': {name: S.sha(raw) for name, raw in bundle.items()},
                                     'phases': list(runtime.PHASES), 'grant_budget': 10, 'executed': False,
                                     'candidate_adopted': False, 'step_20_active': False})
    operation['track_business']['finite_grants'] = 10
    target = (directory, operation, blobs, inner, manifest, nested, sources, source_archive)
    return target, track, two, steps, native, material, recipe, bundle


def prepare(archive, node, *, draft):
    target, track, _, _, native, _, recipe, bundle = compose(archive, node, str(uuid.uuid4()), draft=draft)
    directory, packet, _, _, _, nested, sources, source_archive = target
    directory.mkdir(mode=0o700)
    for name, raw in (('operation.json', track.S.encode(packet)), ('run-manifest.json', nested), ('source9.tar', source_archive)):
        track.P.write_new(directory / name, raw)
    for name, files in (('source9', sources), ('native', native), ('business-recipes', recipe), ('runtime', bundle)):
        track.P.write_source(directory / name, files)
    return directory / 'operation.json'


def read_closed(path, *, draft=False):
    track = previous.mechanism()
    S, P = track.S, track.P
    P.private_path(path.parent, file=False)
    raw = S.read(P.private_path(path, file=True))
    packet = S.unique_json(raw)
    proof.need(packet['schema'] == SCHEMA and packet['status'] == (DRAFT if draft else COMMITTED), 'TRACK_COMPILED_PACKET_REQUIRED')
    composition = compose(Path(packet['tools']['path']), Path(packet['compiled_track']['node_tool']), packet['run_id'], draft=draft)
    target, track, _, _, native, _, recipe, bundle = composition
    directory, expected, _, _, _, nested, sources, archive = target
    proof.need(path == directory / 'operation.json' and raw == S.encode(expected), 'TRACK_COMPILED_PACKET_BYTE_DRIFT')
    track.compare_source9(directory, nested, sources, archive)
    for name, files in (('native', native), ('business-recipes', recipe), ('runtime', bundle)):
        track.exact_tree(directory / name, files)
    return composition, raw


def bindings(track, packet, raw):
    return {**previous.bindings(track, packet, raw), 'compiled_track': packet['compiled_track'],
            'daemon': packet['daemon'], 'image': packet['image'], 'target': packet['target']}


def reviews(track, directory, packet, raw):
    details = bindings(track, packet, raw)
    source, source_hash = track.P.read_review(directory / 'source-review.json', schema=SOURCE_SCHEMA,
                                               bindings=details, scopes=SOURCE_SCOPES)
    literal, literal_hash = track.P.read_review(directory / 'literal-review.json', schema=LITERAL_SCHEMA,
                                                bindings={**details, 'source_review_sha256': source_hash}, scopes=LITERAL_SCOPES)
    proof.need(source['source_author'] == literal['source_author'] == '/root'
               and all(value['reviewer'] not in ('/root/known_worker_restart_source', '/root/track_ack_review')
                       for value in (source, literal)), 'TRACK_COMPILED_INDEPENDENT_REVIEW_REQUIRED')
    return {'source': source_hash, 'literal': literal_hash, 'source_reviewer': source['reviewer'], 'literal_reviewer': literal['reviewer']}


def isolated(fn, **names):
    """Reuse the exact owner methods with local dependencies, leaving the historical modules intact."""
    return FunctionType(fn.__code__, {**fn.__globals__, **names}, fn.__name__, fn.__defaults__, fn.__closure__)


def owner_type(track, two, steps, native, material, bundle):
    guard = isolated(previous.child.require_overlay_packet, OWNER_SCOPE=SCHEMA)
    base_coordinator = isolated(previous.child.coordinator, require_overlay_packet=guard)

    def coordinator(owner, inputs, baseline, evidence):
        owner.report['compiled_track']['runtime_readback'] = runtime.copy_runtime(owner, bundle)
        return runtime.coordinator(owner, base_coordinator(owner, inputs, baseline, evidence))

    child = SimpleNamespace(require_overlay_packet=guard, read_identity=previous.child.read_identity,
                            coordinator=coordinator, RECEIPTS=previous.child.RECEIPTS)
    driver = SimpleNamespace(Driver=runtime.CompiledDriver, OBSERVATION_COUNT=previous.business.driver.OBSERVATION_COUNT)
    owner_adapter = isolated(previous.business.owner_adapter, child=child, driver=driver, PASS=PASS, RESULT_SCHEMA=RESULT_SCHEMA)

    class Owner(owner_adapter(track.owner_type(two, steps, native), material)):
        business_spec = material[0]

        def configure_program(self):
            super().configure_program()
            self.report['schema'] = RUN_SCHEMA
            self.report['limits'].update(candidate_history_only=False, track_business_cases=list(proof.CASES),
                                         candidate_adopted=False, step_20_active=False)
            self.report['compiled_track'] = {'status': 'NOT_RUN', 'invocations': {}}
            self.program.SAFE_FAILURE_STAGES.add(runtime.STAGE)
            codes = re.findall(r"'((?:TRACK_COMPILED_|TRACK_FRESH_)[A-Z0-9_]+)'", self.blobs[
                (HERE / 'retained_runtime.py').relative_to(ROOT).as_posix()].decode())
            self.program.SAFE_FAILURE_CODES |= previous.scoped_codes(self.blobs) | set(codes)
            self.program.SAFE_FAILURE_CODES.add('TRACK_COMPILED_TERMINAL_RECEIPT')

        def provision(self):
            super().provision()
            proof.need(self.resources.cid != self.operation['compiled_track']['predecessor_container_id'],
                       'TRACK_FRESH_COMPILED_TARGET_REQUIRED')

        def track_terminal(self, installed, before, after):
            details = super().track_terminal(installed, before, after)
            self.report['compiled_track']['status'] = PASS
            return details

        def postchecks(self):
            current, raw = read_closed(self.directory / 'operation.json')
            proof.need(raw == self.raw and current[0][1] == self.operation
                       and reviews(current[1], self.directory, self.operation, raw) == self.reviews
                       and track.S.read(track.P.private_path(self.directory / 'attempt.json', file=True))
                           == track.attempt_receipt(self.operation, raw, self.reviews), 'TRACK_COMPILED_PACKET_BYTE_DRIFT')
            self.report['immutable_source_postcheck'] = 'PASS'
            if self.transport.unknown:
                self.report['postcheck_remote_uncertainty_retained'] = True
            if self.report['status'] != track.PASS:
                return
            facts, digest = previous.business.previous_artifact(self.program, 'track-retained-selection-business-results.json')
            invocations = self.report['compiled_track']['invocations']
            proof.need(not self.transport.unknown and self.report['cleanup_full_container_identity_absent'] is True
                       and digest == self.report['track_business']['result']['sha256']
                       and facts['status'] == self.report['compiled_track']['status'] == PASS and facts['schema'] == RESULT_SCHEMA
                       and facts['issued_grants'] == 10 and facts['postproof_full42_preserved'] is True
                       and facts['assertion_promotions'] == 0 and len(invocations) == 4
                       and all(facts['compiled_transactions'][case][phase] == invocations[f'{case}-{phase.lower()}']
                               for case in proof.CASES for phase in runtime.PHASES), 'TRACK_COMPILED_TERMINAL_RECEIPT')

    return Owner


def execute(path, *, approved):
    proof.need(approved, 'TRACK_COMPILED_EXPLICIT_OPERATION_REQUIRED')
    (target, track, two, steps, native, material, _, bundle), raw = read_closed(path)
    directory, packet, *_ = target
    review = reviews(track, directory, packet, raw)
    allowed = track.BASE_ENTRIES | {'business-recipes', 'runtime', 'source-review.json', 'literal-review.json'}
    proof.need(set(item.name for item in directory.iterdir()) == allowed and not track.S.git(ROOT, 'status', '--porcelain'),
               'TRACK_COMPILED_FRESH_DIRECTORY_AND_CLEAN_SOURCE_REQUIRED')
    os.umask(0o077)
    track.P.write_new(directory / 'attempt.json', track.attempt_receipt(packet, raw, review))
    signal.signal(signal.SIGTERM, two.interrupt)
    signal.signal(signal.SIGHUP, two.interrupt)
    return owner_type(track, two, steps, native, material, bundle)(target, raw, review).run()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    make = commands.add_parser('prepare')
    make.add_argument('--draft', action='store_true')
    make.add_argument('--tool-archive', type=Path, required=True)
    make.add_argument('--node', type=Path, required=True)
    verify = commands.add_parser('verify')
    verify.add_argument('--draft', action='store_true')
    verify.add_argument('--packet', type=Path, required=True)
    run = commands.add_parser('execute')
    run.add_argument('--packet', type=Path, required=True)
    run.add_argument(EXECUTE, action='store_true', dest='approved')
    args = parser.parse_args()
    try:
        if args.command == 'execute':
            return execute(args.packet, approved=args.approved)
        path = prepare(args.tool_archive, args.node, draft=args.draft) if args.command == 'prepare' else args.packet
        composition, raw = read_closed(path, draft=args.draft)
        packet = composition[0][1]
        print(json.dumps({'packet': str(path), 'sha256': proof.sha(raw), 'runtime': 'NOT_RUN', 'state': packet['status'],
                          'source_pins': len(packet['source_pins']), 'runtime_files': len(packet['compiled_track']['runtime_files'])}))
        return 0
    except BaseException as error:
        code = getattr(error, 'code', '') or str(error)
        print(code if type(code) is str and re.fullmatch('[A-Z0-9_]{1,100}', code) else 'TRACK_COMPILED_HELD_OR_STOPPED')
        return 1


if __name__ == '__main__':
    sys.exit(main())
