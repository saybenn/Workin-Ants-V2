# Cloud Consent context denial proof

The proof targets `P0C-IMMUTABLE-01/vector.CONSENT-EMPTY.adversarial` on the two immutable source8 migrations. It repeats the two accepted matching NULL and empty cases and adds two controls with a shared nonempty context. Each control changes one binding predicate while the authenticated App scope for attempting the ConsentLog insert stays SH-007.v1.

| Case | Before the attempted proof |
| --- | --- |
| `null-context` | Presentation and proof use SQL NULL. The global context registry denies the pair. |
| `empty-context` | Presentation and proof use the empty string. The global context registry denies the pair. |
| `wrong-action` | Presentation uses SH-007.v1, and the submitted proof uses SH-008.v1. |
| `wrong-context-kind` | Presentation uses ConsentLog, and the submitted proof uses ConsentPresentation. |

The earlier Cloud Consent run independently verified the two empty-context denials and cleanup. This version reuses its exact two-row synthetic Identity setup, App and issuer transport, Consent guards, and 42-table state observer. The owning operation binds the accepted two-migration setup and the pinned PostgreSQL 17.11 image to a fresh disposable target. Each case stages synthetic test-only content and one presentation inside the restricted App transaction using three independently committed issuer grants. The App preread confirms an exact subject, content, hash and interval and identifies one distinct denial predicate. A valid case must reach the exact `consent_guard()` line 17 with SQLSTATE `P0001`, one before marker, no success acknowledgment, and exit 3.

After each rollback, the operation confirms closed clients, all 100 original triggers, unchanged native schema and zero case residue. The retained results contain all 42 per-table fingerprints before seed, after seed and after each rollback, with only the exact 3, 6, 9 or 12 issuer grant IDs excluded from the corresponding state comparison. Separate restricted issuer reads check all 21 grant fields. The final owner checks replay both migration records and all eight ledger columns before the exact resource cleanup.

This is synthetic, rollback-only evidence. One assertion can be considered for admission after independent replay of the actual run. Consent publishing, affirmative acceptance, withdrawal, legal applicability and AgeGate append still require their own proof.

Run source-only checks with the pinned Cloud pglast 7.21 installed.

```sh
python -B scripts/sql-review/cloud-consent-context-adversarial-v1/prepare.py \
  --fixture-run-id 13572468-1246-4ad8-9c12-02468ace2468
python -B -m unittest discover -s scripts/sql-review/cloud-consent-context-adversarial-v1 -v
```

Generate a new owning packet with `operation.py prepare --tool-archive "$tool_archive"` from committed source. The execution path requires an independent source review, a literal review of the exact fresh live target and the single-use reviewed operation identity.
