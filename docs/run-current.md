# Current local reproduction guide

This is the current guide; early checkpoints in run-local.md remain historical. The latest verified complete regression is236 checks OK, zero skips, PostgreSQL17.11, confirmed cleanup atf6bf3e5; [receipt048](build-loop/receipts/048-trace-gate.json) reconciles that result. Subsequent reference/evaluation source atdf3b0a6 awaits check051. Check BUILD-STATE.json before claiming a later total.

## Environment and integrity

Run from the repository root. The version file currently requests Python3.14.7; the owned interpreter observed on2026-11-10 reports3.14.8. This discrepancy is recorded and must be reconciled before final reproduction; dependencies and wheel hashes are pinned in ../requirements.lock and ../pyproject.toml. Use only an owned on-disk environment, not /tmp or a global installation. The existing tested environment is:

```sh
/home/rahil/scratch/bank-ai-agent-runtime/build-loop/.venv/bin/python --version
/home/rahil/scratch/bank-ai-agent-runtime/build-loop/.venv/bin/python -m bank_agent.fixtures fixtures/acme-v1
/home/rahil/scratch/bank-ai-agent-runtime/build-loop/.venv/bin/python -m bank_agent.contracts fixtures/acme-v1/proposal.json
```

For a fresh owned environment, create it using the pinned interpreter and install binary wheels from the hash lock. The documented install command used by the build is:

```sh
UV_CACHE_DIR=~/scratch/bank-ai-agent-runtime/build-loop/uv-cache uv pip install --python ~/scratch/bank-ai-agent-runtime/build-loop/.venv/bin/python --only-binary=:all: --require-hashes -r requirements.lock
```

Do not overwrite an active environment, alter a global Python configuration, pull a replacement database image or change a lock merely to obtain a passing run. A fresh installation must be verified on its actual host; these instructions are not proof that a new machine has passed.

## Full behavior check and ownership

First reconcile pending_workload in ../BUILD-STATE.json. Never launch the following command alongside an existing instance. When no owned check remains, use the shared gate:

```sh
/usr/bin/python3 /home/rahil/.t3/projects/main/scripts/workload_budget.py run --project bank-ai-agent-runtime --wait-seconds 3600 -- /home/rahil/scratch/bank-ai-agent-runtime/build-loop/.venv/bin/python scripts/postgres_integration.py --all
```

The runner uses the digest-pinned image in ../dev-stack.json, no published ports and an owned socket/mount. It prints the container name/nonce before creation, requires real PostgreSQL and refuses a skipped/empty suite. Each test gets its own migrated synthetic schema. The final runner result, test result and cleanup must all agree. Admission timeout means no test result. Wrapper/session loss alone means neither success nor failure; reconcile exact process identities and durable logs. Do not run integration discovery directly without the guarded runner, where environment-based skips could hide missing PostgreSQL.

The harness is the current deterministic demonstration surface. It exercises actual HTTP and database boundaries rather than generating a report from expected values. The full command includes these observed journeys:

| Journey | Existing methods / files |
|---|---|
| Worker proposal; reviewer inspect/approve; execution | test_http_research_approval_execute_and_auth_boundaries in ../tests/integration/test_case_service.py |
| Scripted source read and case only after separate fixture approval | ../tests/integration/test_research_scenarios.py |
| Changed action hash denied | test_c03_changed_hash_rejected in ../tests/integration/test_case_service.py |
| Same operation retry and20 deliveries produce one case | ../tests/integration/test_case_service.py |
| Both revocation/commit orders | ../tests/integration/test_security_order.py |
| Kill before/after durable boundaries | ../tests/integration/test_recovery.py |
| Lost response and original-operation reconciliation | ../tests/integration/test_unknown.py |
| Restricted research role and service lifetime | ../tests/integration/test_research_database.py |
| Trace export/playback | ../tests/integration/test_trace_replay.py and ../tests/unit/test_trace.py; safe export/playback/policy replay/CLI verified in236 baseline |

These are synthetic/scripted tests, not a live-model demo, analyst approval, real bank workflow or human usability observation. A dedicated consolidated CLI demo and final integrated packaging remain unfinished.

## Recovery, reset and restore boundaries

After unknown dispatch, inspect/reconcile the original proposal/action; do not issue a new save or operation key. The trusted operator interface in [operator-cli.md](specs/operator-cli.md) supports prepare, dispatch, inspect, reconcile and cancel, without approval or automatic retry. Use the existing explicit owned socket/schema and worker; never substitute production connection settings. [Manual recovery policy](specs/manual-recovery.md) retains unresolved outcomes instead of inferring no commit from absent status.

Normal reproduction creates a fresh database/schema from migrations and fixtures and removes only its own resources. This is a reset, not restoration of a lost committed database. Process/post-commit recovery and database restart checks are distinct from a backup/restore drill. Do not claim disaster recovery, backup retention or production RPO/RTO. A consolidated backup/restore runbook and its actual exercise remain part of final local delivery.

## Model, trace and publication boundaries

Provider adapters are buildable and have loopback protocol fixtures. No actual application model has been run. Existing credentials/subscriptions do not authorize API spending. There is no default live model/backend. Trace playback uses recorded fixtures and a virtual preparation marker; it is not case execution, receipt authentication or fresh approval. [Safe trace contract](specs/safe-trace.md) lists unfinished S4 work. The local trust-auth socket, synthetic bearer verifier and same-UID processes are not production authentication or hostile-code OS containment.

Keep real identities/data/payments, external publication/deployment/messages and sibling edits outside this guide. Do not manufacture human review, semantic labels, independent attacks or timing/cost figures. See [criterion ledger](criterion-ledger.md) and [completion status](completion-receipt.md) for outstanding work.
