# S3 research-child environment

The spawned target now clears inherited environment variables before constructing CaseService, preventing ambient administrative fixture DSNs and PG service settings from configuring the child. The explicit DSN remains private host configuration. Parent environment is unaffected. This occurs after spawn startup/imports and is not OS sandboxing or memory erasure.

The targeted regression reproduced inheritance before the fix. An intermediate check exposed an invalid principal in the test fixture; that fixture was corrected and both failures are retained. The repaired check passed, as did the actual spawned-process route-denial and child-cleanup check.

Full regression admission timed out (exit75); zero PostgreSQL checks ran. The pending role/migration/provider work remains unverified. Expected225 methods is not a passing result. [Exact commands, logs and hashes](035-child-environment.json). Next: fair admitted full PostgreSQL verification, then S3 exit-gate assessment. Existing schedule remains enabled; resource waiting increments no failure counter.
