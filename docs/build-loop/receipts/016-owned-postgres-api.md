# Owned PostgreSQL API harness and regression checkpoint

The narrow host-controller adapter replaces the hanging Docker CLI in both PostgreSQL scripts. Real PostgreSQL17.11 commit/rollback/restart smoke passed with nonce-checked cleanup. No image pull, shared daemon restart, global config or other-project cleanup.

The first full run on `5cd947e` executed154 checks:153 passed,one C07 positive-control fixture error,zero skips. All103 component checks passed;50/51 PostgreSQL checks passed,including twenty deliveries,exact expiry,revocation orderings,scope and receipt reconciliation. The numeric policy identifier violated the unchanged schema. `1f05137` corrects it to `policy-v2` and retains every assertion. Its rerun exited75 before shared admission; **no full corrected-source pass or S1 promotion**. The interrupted test container and its exact scratch directory were separately observed absent.

[Exact commands/results/provenance](016-owned-postgres-api.json), [current source/config/fixture hashes](016-source-hashes.json), [failing-run Git hashes](016-red-hashes.json), [smoke Git hashes](016-smoke-hashes.json). Early test-first import failure and initial100-check source snapshots were not captured; this limitation is explicit.

Next: pending gated154-check regression,then S2 durable dispatch and actual process-death recovery. Capacity/fairness waiting preserves the existing schedule and is not a failed implementation iteration. Real-model authorization,full benchmark integration,independent/domain/human-value proof and later local stages remain open. Builder owns the authored code/fixtures/oracles; no independent review or10/10 claim.
