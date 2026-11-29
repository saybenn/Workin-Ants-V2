# Cloud AgeGate immutable row denials

This operation targets `P0C-IMMUTABLE-01/vector.AGE-APPEND.adversarial` on a fresh, independently reviewed disposable PostgreSQL 17.11 target. The two source8 migrations by SHA-256 are unchanged from the accepted sequence. The underlying runner verifies actual restricted logins, original-grantor finalization, native catalog and both real migration records, repeated-deploy no-op, and exact resource cleanup.

Setup projects only the first synthetic User, UserSecurityProfile, AgeGateAttempt and AgeGateBlock from the independently accepted SixRead fixture. The bootstrap transaction temporarily disables only the four matching deferred `owner_commit` triggers, inserts the four fixtures, flushes deferred checks, and restores the original triggers before commit. The physical guards, native constraints and RLS stay enabled. The closed readback establishes all 42 tables empty before setup, exactly four synthetic rows after setup, restored original 100 triggers, full native parity, and separate digests over the exact retained Attempt and Block rows.

| Case | Restricted App statement |
| --- | --- |
| `attempt-result-rewrite` | Change the existing synthetic Attempt result to `blocked_underage` |
| `attempt-delete` | Delete the same Attempt by exact UUID |
| `block-extension` | Extend the retained synthetic Block by one day |
| `block-delete` | Delete the same Block by exact UUID |

Each statement runs inside a fresh authenticated `wa_app_runtime` READ COMMITTED transaction. The same backend confirms the enabled schema and referenced SELECT permissions, missing UPDATE and DELETE privileges, non-bypass role, and native RLS before attempting the statement. No request context is bound and no issuer grant is created because the test concerns the native table ACL. The precise PostgreSQL table-denial SQLSTATE `42501` must have the exact relation and `aclcheck_error` location, one before marker, no success acknowledgment, and client exit 3. Each denied App backend and all other clients must be absent before independently observing the exact immutable row and all 42 table fingerprints. Every business table including the grant table must match the seeded checkpoint after each denial.

This proves four native table permission denials over retained synthetic evidence. The fixture bootstrap qualifies neither genuine AgeGate append nor eligibility, current age policy, public consent, or real identity provisioning. The operation reports zero automatic assertion promotions at Posture D.

Use the pinned Cloud PostgreSQL parser for offline generation and tests.

```sh
python -B scripts/sql-review/cloud-agegate-immutable-v1/prepare.py
python -B -m unittest discover -s scripts/sql-review/cloud-agegate-immutable-v1 -v
```

Generate a new owning packet with `run.py prepare --tool-archive "$tool_archive"` from committed source. Run `verify` to reconstruct it. The `execute` command requires the exact committed packet, its independent source review, the independent literal review of the fresh live target, and the single-use reviewed entry flag.
