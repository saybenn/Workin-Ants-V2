# Cloud submitted PrivacyRequest database proof

This owning draft targets `P0C-TABLE-PrivacyRequest-ALLOW/positive.wa_app_runtime.insert`. The source8 registry already authorizes that exact operation for one synthetic subject under `SH-049.v1` and `owner:orchestrateWorkflowSteps`. It uses the accepted PostgreSQL 17.11 Cloud two-history owner and exact App and separate issuer transport. Only two accepted synthetic User/security pairs are seeded as privileged setup, with their original triggers restored in that transaction. The remaining operations use actual restricted logins. Posture D is in effect and Step 20 is inactive.

The successful App case inserts one `access/submitted` PrivacyRequest at revision and generation zero, its committed command identity, and the exact closed owner evidence from the source row in the same transaction. The command digest is the hash of that real closed evidence and its schema ID is the existing PrivacyRequest evidence schema. Its `result_body` is SQL NULL under the current source8 result constraint. The draft qualifies the physical source commit and does not implement a replayable SH-049 result or a Privacy completion.

The control uses a separate synthetic subject, request, and command. It reaches the same actual submitted-row and command prefix with the evidence row absent. The App process must then report `P0001` at the exact deferred `commit_privacyrequest()` source line with the before marker only and exit 3. Its request and command must be absent after rollback. The separately committed issuer row persists and is checked under the issuer login independently of the App result.

Full42 row counts and hashes are compared before seed, after seed, after commit, and after rollback. At commit the three business tables and issuer table each gain one exact row. The control adds only its issuer grant. The operator requires actual PostgreSQL authentication, closed clients, native parity, both immutable migration rows and full eight-column ledger parity, and exact controlled cleanup. Runtime and assertion promotions start at `NOT_RUN` and zero. Independent replay may consider only the selected open insert assertion.

Run the pure draft commands in scratch under the pinned pglast 7.21 installation.

```sh
python -B -m unittest discover -s /path/to/owner-draft -v
python -B /path/to/owner-draft/operation.py prepare --draft --draft-checkout /path/to/checkout --tool-archive /path/to/pinned-tools.tar.gz
python -B /path/to/owner-draft/operation.py verify --draft --draft-checkout /path/to/checkout --packet /path/to/operation.json
```

For a committed packet, place the owner files and `draft/` below `scripts/sql-review/cloud-privacy-submitted-v1`. Omit `--draft` and `--draft-checkout` for exact source preparation and verification. Use fresh independently reviewed `source-review.json` and `literal-review.json` files bound by the wrapper, followed by the single-use execution flag. Current artifacts are source-only. Verification, instructions, retention, disposition, export, actual P0-F and product behavior require their own qualification.
