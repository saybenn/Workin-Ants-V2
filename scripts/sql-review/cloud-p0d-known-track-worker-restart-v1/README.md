# Controlled Track worker replacement for one known Work item

This proof uses the accepted Customer, Work, Track and recovery adapters on a fresh reviewed Postgres 17.11 target. Both immutable source8 migrations, the previously registered role scopes, and the exact synthetic fixture are pinned. The first Node process schedules and claims the one known Work item, commits the Track effect, closes all client connections, and exits before the Work item is marked complete.

The owner verifies the first process's exit and closed pipes before checking the expired lease against PostgreSQL's clock. The replacement process opens after that observation. It uses fresh Worker and issuer connections. It receives the known Work ID and intent from the pinned fixture and the original Customer receipt's timestamp from the verified observer. Its private input contains the Worker and issuer credentials and the verified predecessor deadline. The original lease handle stays in the first process.

The replacement claims fence 2 and completes the Work item using the original attached fence-1 result. A repeat completion returns unavailable. Both Node process IDs and actual exit codes are retained. The independent observer checks all 42 table counts and digests, unchanged Track rows, only the expected Work and issuer-grant changes, all eight columns of both migration records, and exact cleanup.

The evidence ceiling is controlled, verified process replacement for a known Work item and the existing completion scopes. Dispatcher discovery, abrupt crash, actual network loss, and receipt recovery after lease expiry remain separate. Phase 0 posture D and Step 20 inactive apply.

Run the focused model and transport tests with the pinned Node 24.22.1 on PATH and reviewed pglast 7.21 on PYTHONPATH. From scratch set WA_TRACK_WORKER_RESTART_CHECKOUT to the absolute source checkout and run python -B -m unittest -v test_run. Source-only preparation uses run.py prepare --draft --draft-checkout with the absolute checkout and --tool-archive with the exact pinned archive. The verify command uses the same draft flags and --packet with the returned literal path.

Actual execution is a separate approved operation. Prepare from the committed source, bind independent source and fresh-target reviews using the exact schemas, then use the single-use --execute-reviewed-cloud-p0d-known-track-worker-restart-v1 switch. The inherited owner verifies the private role transport and stops further SQL on sticky uncertainty. Preserve actual process, database, source and cleanup evidence from any stopped attempt.
