# Cloud foreign Consent binding denials

The operation targets `P0C-IMMUTABLE-01/control.foreign_consent` on the two unchanged source8 migrations for PostgreSQL 17.11. The accepted four-case Cloud proof supplies the App and issuer transport, named Consent grants, exact guard, full 42-table observer and verified migration harness. The live operation requires a new isolated target and independent source and literal review.

| Independent change | Exact Consent guard outcome |
| --- | --- |
| Submit another synthetic User under the current User's SH-007 grant | `42501`, line 4, accepting subject is not current principal |
| Submit an existing alternate ConsentContentRevision | `P0001`, line 17, exact consent binding required |
| Change only action owner, action, context owner, context kind, context ID, or rendered hash | `P0001`, line 17, one case for each separate value |
| Remove only the exact Presentation relationship capability | `P0002`, line 6 at SQL statement, query returned no rows |
| Remove only the exact ContentRevision relationship capability | `P0002`, line 7 at SQL statement, query returned no rows |

Both Identity rows and their matching security profiles are synthetic. The trusted setup restores the two exact deferred owner triggers before behavior. All Consent content and presentation writes stay in individual restricted App transactions. The presentation grant proves that both prerequisites exist and captures the real synthetic presentation timestamp. The actual proof statement uses this exact bounded value and a literal `INSERT VALUES`. In the missing-relationship cases the SH-007 grant keeps every field capability and omits only the named relationship token. The preread independently confirms the expected one absent row and one visible row before the proof reaches the corresponding strict database read. The fixed PostgreSQL source references define the specific `P0002` error and SQL statement frame. [PostgreSQL source reference](guard_reference.json)

Every case uses an actual App transaction and separately committed issuer grants. The foreign-content case needs a second publisher grant for its actual alternate content row. Ten cases account for exactly 31 issued grants. Each attempt must produce only the before marker and the exact target diagnostic, exit with code 3 and close the actual App backend. After each rollback the operation checks exact fixture residue, all 100 triggers, full native parity, all 42 table fingerprints and the cumulative immutable grant records. It saves the table fingerprints and separately verifies all 21 grant fields. The final owner check compares the two actual migration records and all eight ledger columns before independently verified cleanup.

The proof covers ten synthetic denials, with one selected assertion available for independent admission after actual execution. Legal applicability, actual publication and rendering, affirmative acceptance, durable proof, withdrawal, and P0-E authority remain separate.

Use the reviewed pglast 7.21 environment for source-only checks.

```sh
python -B scripts/sql-review/cloud-consent-foreign-v1/prepare.py \
  --fixture-run-id 13572468-1246-4ad8-9c12-02468ace2468
python -B -m unittest discover -s scripts/sql-review/cloud-consent-foreign-v1 -v
```

From committed source, prepare a new target packet with `run.py prepare --tool-archive "$tool_archive"`. Verify the exact packet, independently review the source and the literal fresh target, then use the reviewed single-use execution entry.
