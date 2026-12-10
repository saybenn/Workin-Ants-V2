# Executed checks

The source anchor is `9bba4585398b830dbbcf677ddd7f739216efead0`. Commands ran from the isolated branch checkout with Python 3.12.14 and Node 24.22.3, except where the retained proof suite required its pinned Node 24.22.1. The fixtures use synthetic in-memory data. All three new PostgreSQL paths and their integrated result remain `NOT_RUN`.

| Check | Observed result |
| --- | --- |
| `node --check` and `node` on each of this packet's three `.mjs` files | Discovery 34 assertions. Scheduling 36 tests, zero failures. Terminal 44 expected outcomes, including 3 historical reads, 19 denials and 22 unavailable results. |
| `PYTHONDONTWRITEBYTECODE=1 python scripts/check-context.py` | PASS. Existing static warning for 124 Prisma models without checked-in CREATE TABLE coverage. |
| `PYTHONDONTWRITEBYTECODE=1 python scripts/check-foundation.py` | PASS, zero errors, 132 contracts and 13 workflows. |
| `PYTHONDONTWRITEBYTECODE=1 python tests/contracts/reference_protocols.py` | 27 reference cases passed. |
| Existing known Work, claim race and first Free Track offline unit suites | 11, 4 and 6 tests passed respectively. The first known Work attempt stopped at compiler input setup. A rerun copied only the two verified TypeScript 5.9.3 files into the task clone. The suite independently checks their pins. Temporary copies were removed. |
| Existing higher-fence Track completion offline unit suite | 3 tests passed after adding the existing reviewed pglast 7.21 to `PYTHONPATH`. The default-environment attempt passed two tests and stopped in the third because pglast was unavailable there. |
| Existing Track withheld-ack offline unit suite | 3 tests passed under pinned Node 24.22.1 with `NODE_OPTIONS='--test-isolation=none --test-reporter=tap'`. Default and TAP-only attempts each reported one wrapper failure because the child output lacked its driver-double success marker despite exiting zero. Direct execution produced the marker. The successful retry ran the original suite and checked that marker. |
| Existing replacement worker offline unit suite | 4 tests passed under pinned Node 24.22.1 with pglast 7.21. |
| Local Markdown links and patch | Relative Markdown destinations exist. Patch content is limited to this review packet and was checked against the base tree. |

To reproduce the model results, run the following from the checkout.

```sh
packet=review-output/p0d-customer-default-free-recovery
for fixture in "$packet"/*.mjs; do
  node --check "$fixture" || exit
  node "$fixture" || exit
done
```

For the retained offline suites use `python -B -m unittest discover -s <suite-root> -p test_run.py` in the same checkout. The six suite roots follow, with checkout environment variables where accepted.

- `scripts/sql-review/cloud-p0d-known-work-v1` with `WA_KNOWN_WORK_TEST_ROOT="$PWD"`.
- `scripts/sql-review/cloud-p0d-known-work-claim-race-v1` with `WA_KNOWN_WORK_CLAIM_RACE_TEST_ROOT="$PWD"`.
- `scripts/sql-review/cloud-p0d-known-track-v1` with `WA_KNOWN_TRACK_TEST_ROOT="$PWD"`.
- `scripts/sql-review/cloud-p0d-known-track-recovery-v1` with the reviewed pglast 7.21 on `PYTHONPATH`.
- `scripts/sql-review/cloud-p0d-known-track-ack-v1` with `WA_TRACK_ACK_TEST_ROOT="$PWD"`, the exact Node binary and the reporter options above.
- `scripts/sql-review/cloud-p0d-known-track-worker-restart-v1` with `WA_TRACK_WORKER_RESTART_CHECKOUT="$PWD"`, the exact Node binary and pglast 7.21.

## SHA-256

| Input | Digest |
| --- | --- |
| `discovery-fixture.mjs` | `175d444484c20f9e9c2c03f8cc9e4eb27563e4a13107fa946c74ad9e34d8ffd3` |
| `scheduling.fixture.mjs` | `210733d0734d2d0cc3396193c134e7001883425265b3fc289d74c647309ed49f` |
| `terminal-receipt.fixture.mjs` | `eece54e63efcf7af74d49f00960968099de4a5767d2bd0dc57bc3581c98bf58c` |
| `20261117000100_f0_local_initial/migration.sql` | `5ae39abf991f9c189e367eb6ab6968b0ad50836bf4220ac27ef8c18306ac26ad` |
| `20261120000100_f0_runtime_lease_branch_v1/migration.sql` | `49c3345c281d8ef62355d5392d02085d5fdfa71f7193e7e0bd4264562c33cfb7` |
| `review-output/track-retained-base-candidate-v1/migration.sql` | `ae7b94aae1689b54d6da0b9443b2512087018270774124f2b1d012f65f6ddcdb` |

Both original migration hashes matched the recovery assessment. The retained append hash identifies the separate candidate. The suite inputs `node_modules/typescript/package.json` and `node_modules/typescript/lib/typescript.js` matched the known Work packet pins `822ef7ca6452205657b6288b066481ecf508bfbf43455d715cf7d3ec457561e6` and `3ae902c92cc44dace175c0e69e13a4b0899f6983c6121d76b9ab8dd5795e7675`. [Assessment](../../context/reconciliation/cloud-phase0-evidence/2026-11-27/p0d-bounded-entry/restart-terminal-read-assessment.json) · [Known Work source pins](../../scripts/sql-review/cloud-p0d-known-work-v1/child/manifest.json)

## Previously accepted transaction and receipt evidence

These are published witness records from distinct disposable PostgreSQL runs. XIDs are local to each run. The recorded Track result SHA-256 was `bdc2bd1071caa508338f8f91009d4d6b6d4e1c1ed5aacd282775db1b10a7f10c` on enrollment and its corresponding recovery in each run.

- **Known schedule and replay.** Runtime XID 776 and issuer XID 777 committed one pending Work item. Runtime XID 778 and issuer XID 779 returned `already_scheduled` for the same Work under the original User scope. Full Work row equality and a single issuer-only delta witness the replay. [Schedule and replay acceptance](../../context/reconciliation/cloud-phase0-evidence/2026-11-27/work-d09e3bd8/acceptance.json)
- **Controlled replacement.** Worker XID 792 with issuer XID 793 committed the 12-row effect group and attached it to Work at fence 1. Worker XID 796 with issuer XID 797 completed the known Work at fence 2, returned that same digest and inserted zero attempts. Worker XID 798 with issuer XID 799 returned unavailable with zero completion rows on the second call. The independent 42-table readbacks confirmed original effect retention. [Enrollment](../../context/reconciliation/cloud-phase0-evidence/2026-11-27/track-worker-restart-24457898/evidence/noop-known-track-enroll-node.json) · [Completion](../../context/reconciliation/cloud-phase0-evidence/2026-11-27/track-worker-restart-24457898/evidence/noop-known-track-complete-node.json) · [Repeat completion](../../context/reconciliation/cloud-phase0-evidence/2026-11-27/track-worker-restart-24457898/evidence/noop-known-track-complete-again-node.json) · [Acceptance](../../context/reconciliation/cloud-phase0-evidence/2026-11-27/track-worker-restart-24457898/acceptance.json)
- **Withheld enrollment response.** Worker XID 781 with issuer XID 782 committed one enrollment attempt. Its driver acknowledged commit while the application received an unconfirmed result. Worker XID 794 with issuer XID 795 replayed under the original live lease and returned the same result digest with zero new attempts. The independent readbacks retained one enrollment receipt and only the separate grant persisted on replay. [Enrollment](../../context/reconciliation/cloud-phase0-evidence/2026-11-27/track-ack-140a0f39/evidence/noop-known-track-enroll-node.json) · [Replay](../../context/reconciliation/cloud-phase0-evidence/2026-11-27/track-ack-140a0f39/evidence/noop-known-track-replay-node.json) · [Acceptance](../../context/reconciliation/cloud-phase0-evidence/2026-11-27/track-ack-140a0f39/acceptance.json)

The task created no live database or service resources. Both original checkout paths retained clean status and their original HEADs. The task checkout and transport patch are intentionally retained.
