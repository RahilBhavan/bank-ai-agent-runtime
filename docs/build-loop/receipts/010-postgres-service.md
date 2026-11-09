# Real PostgreSQL case service and HTTP slice

Code `7bf35a9e5c3f0513008d810da7bca6ec130a117c` adds schema/migrations, same-DB security fence, immutable proposal storage, synthetic worker/reviewer credential separation, inspect/approve/execute/status/cancel HTTP boundary and atomic case/action/consumption/journal writes. Operator fixture/observer/revoke methods are not HTTP/model tools.

Actual evidence: 72 component/auth checks passed, followed by 13 real PostgreSQL 17.11 checks with zero skips, including HTTP approved save,20 simultaneous deliveries, both revocation serial orders with observed SQL lock wait, invalid scope/hash/expiry/version, rollback before write and lost reply after commit. Plain discovery's13 DB skips were not counted as passes. PostgreSQL commit/rollback/restart smoke also passed.

Initial integration cleanup failed on image-owned sticky socket files. Restored ownership, gracefully stopped only the owned container, removed its volume/socket folder and reran successfully. The exact prior owned stale folder was reconciled and removed. No other job/service was touched. [Commands/source-fixture-config hashes and validation limits](010-postgres-service.json).

**Latest source is not fully reverified:** after the successful13-check run, corrected committed-key/different-hash response to idempotency_conflict and added that check plus post-commit cancellation. The resulting15-check run was not admitted (exit75, latest sample2527.20 MiB). Previous13-check source is archived in owned scratch with hashes; do not attribute those results to changed bytes. Existing unchanged component files retain their passing evidence.

S0 and pure contract/protocol/import components now have admitted verification. Full S1-service/races remain in progress: nonempty v2 query/calculation reconciliation still fails closed; broader authority/isolation matrix remains pending. S2 durable execution, genuine process crashes, stale-worker fencing and recovery are not implemented. No actual model/independent/domain success is claimed. Schedule stays enabled; next is the latest15 real DB checks, then those remaining local stages.
