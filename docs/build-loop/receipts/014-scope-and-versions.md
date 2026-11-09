# Approval scope/version controls — verification pending

Implemented nine test-first controls across subjects, tenants, distinct proposals, retained v1 versus v2, unsupported versions, current read access and fresh approval after policy/resource changes. Corrected the existing C06 denial classification: inactive membership gives `access_revoked`; active missing permission/role remains `access_denied`. Source commit `8971d0f`. No schema/approval migration or acceptance reduction.

**No new application tests executed.** The admitted test-first run timed out in Docker startup90s and cleanup inspection15s before PostgreSQL readiness. Subsequent bounded inspections also timed out. The previous117-check PostgreSQL pass is retained; the new126-check revision is unverified. [Exact commands, hashes, log and owned cleanup target](014-scope-and-versions.json).

Pending cleanup is only `bank-agent-integration-9bbf8505fec1`, owner nonce `9bbf8505fec14d5b9932b128c397f366`, and its exact `pg-9bbf8505` scratch path. Reconcile ownership/status before another database start; no shared Docker restart or other-project cleanup was performed. Two diagnostic client commands owned by this iteration were terminated after stalling; all diagnostic sessions have ended.

Next: recover owned cleanup and admit126 real PostgreSQL checks; provider adapter/offline preparation remains independently authorized. Existing task stays enabled, with source work saved and no no-progress failure increment. Full S1, durable S2 and later local stages remain unfinished; real-model/domain/independent proof remains separate.
