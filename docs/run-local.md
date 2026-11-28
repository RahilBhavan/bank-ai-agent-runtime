> Current guide: [run-current.md](run-current.md). The checkpoints below are historical; later state/receipts supersede their pending/total claims.

# Local development and verification

Current implementation: frozen fixtures, closed v1/v2 proposal contracts, diagnostic rational calculator, selected AgentDojo component replay and bounded scripted research-to-proposal protocol. A basic same-PostgreSQL case/approval service and loopback HTTP boundary are now implemented and exercised; full v2 receipt reconciliation, persistent worker recovery and actual-model transports remain pending. Run from the repository root with the tested Python 3.14.7 interpreter (`.python-version`); the current fixture command uses only the standard library. No dependency install or external model is required.

## Frozen example

```sh
python3 -m bank_agent.fixtures fixtures/acme-v1
```

Exit 0 returns a content-free integrity receipt with the exact proposal action hash from the planning contract. Invalid bytes or duplicate JSON keys return exit 2 with a reason code. This checks the Git-pinned authored fixture, not general RFC 8785 conformance, production authentication, financial semantics or application authorization. A co-located manifest can be edited along with content; it is not a signature. Fixture hashing deliberately refuses values outside the ASCII/safe-integer subset; S1-contracts must add the general canonicalizer and its official vectors.

The five frozen files are proposal, policy, evidence, synthetic identities and source text. Memberships are sample inputs only, never an alternate production login. All examples are developer-exposed. No source text or credential is printed in the receipt.

## Resource-gated checks

Before full suites or database work, inspect shared capacity. `--wait-seconds` limits admission waiting only; do not wrap a running database smoke in a timeout that could interrupt its cleanup.

```sh
/usr/bin/python3 /home/rahil/.t3/projects/main/scripts/workload_budget.py status
/usr/bin/python3 /home/rahil/.t3/projects/main/scripts/workload_budget.py run --project bank-ai-agent-runtime --wait-seconds 45 -- python3 -m unittest discover -s tests/unit -v
/usr/bin/python3 /home/rahil/.t3/projects/main/scripts/workload_budget.py run --project bank-ai-agent-runtime --wait-seconds 45 -- python3 scripts/postgres_smoke.py
```

An admission failure means checks did not execute. Never report them passed or rerun the same heavy work outside the gate. Other projects retain their place in the shared queue.

`dev-stack.json` pins an already cached official PostgreSQL 17 image by digest as the local development alternative to the architecture's recommended 18. PostgreSQL 17 documents the required [row-lock primitives](https://www.postgresql.org/docs/17/explicit-locking.html). This choice does not change the planned locking/transaction checks; revisit version coverage before final regression. The [official image documentation](https://hub.docker.com/_/postgres) describes container initialization. Actual server version and behavior must come from the smoke result, not from a tag.

The smoke creates a randomly owned, CPU/RAM-capped container with network disabled, no published ports and no host mounts/secrets. Local trust auth is confined to that disposable container; it is not the application's auth implementation. It checks commit, rollback and persistence across a PostgreSQL restart, then removes its own container and anonymous volume. It never touches another project's container or database. A Docker failure during creation triggers ownership-based cleanup reconciliation. A cleanup failure yields a failed command, never a passing receipt.

At the initial S0 checkpoint, only fixture CLI checks and syntax checks have run. Unit tests and real PostgreSQL smoke remain pending shared resource admission. These are not substitute evidence for AC-01–AC-16. Subsequent state/receipts record actual progress.

## Latest S0 checkpoint

Iteration 2: all nine fixture boundary unit tests passed under the shared gate. JSON overflow and oversized integer conversion now yield typed CLI errors; they do not emit tracebacks. An isolated Python 3.14.7 environment exists at `~/scratch/bank-ai-agent-runtime/build-loop/.venv`; no third-party runtime packages have been installed. Real PostgreSQL smoke still awaits admission, and no application AC is passed. See [receipt 002](build-loop/receipts/002-s0.md). Resume only the pending database smoke unless new changes invalidate the unit results.

## Proposal contracts (S1-contracts, implementation in progress)

The pure contract module is independent of PostgreSQL. The stage graph now separates S0-fixtures from the S0 database gate; S1-service still requires both S0 and S1-contracts. The shared JSON parser extraction requires the existing fixture tests to pass again in the combined gated regression before either component is declared verified at this revision.

Dependencies are pinned in `pyproject.toml` and `requirements.lock` (including distribution hashes). They were installed as binary wheels in the owned scratch environment, without a source build or global Python changes. To reproduce from the repo root:

```sh
UV_CACHE_DIR=~/scratch/bank-ai-agent-runtime/build-loop/uv-cache uv pip install --python ~/scratch/bank-ai-agent-runtime/build-loop/.venv/bin/python --only-binary=:all: --require-hashes -r requirements.lock
~/scratch/bank-ai-agent-runtime/build-loop/.venv/bin/python -m bank_agent.contracts fixtures/acme-v1/proposal.json
/usr/bin/python3 /home/rahil/.t3/projects/main/scripts/workload_budget.py run --project bank-ai-agent-runtime --wait-seconds 45 -- /home/rahil/scratch/bank-ai-agent-runtime/build-loop/.venv/bin/python -m unittest discover -s tests -v
```

The contract CLI inspects schema/canonical hash and explicitly reports `authorization:not_evaluated`. It cannot create an approval or case. The model-facing CaseRequest excludes identity and action credentials. `prepare_proposal` receives server-resolved context/eligible evidence, validates destination/references, and creates a deeply immutable snapshot whose canonical bytes include all action fields. A content-binding check is only one necessary execution check; the service must still authenticate, apply current authority/expiry/revocation, deduplicate and commit atomically.

Schemas in `schemas/` are derived from the Pydantic models, which remain authoritative. Strict JSON preprocessing rejects duplicate keys and nonfinite/overflow input before model parsing; strict types forbid coercion and unknown/nested fields. Text is preserved without Unicode normalization. Timestamp/version/digest shape, content sizes and evidence span count are bounded. Pydantic strict validation is documented in the [first-party guide](https://pydantic.dev/docs/validation/latest/concepts/strict_mode/).

Canonicalization uses Trail of Bits' `rfc8785==0.1.4` (Apache-2.0); Pydantic 2.14.3 is MIT. Wheel license files were inspected. The [RFC 8785 sections 3.2.2–3.2.3 examples](https://www.rfc-editor.org/rfc/rfc8785.html) ground numeric serialization and UTF-16 property-order tests; other binding/mutation cases are developer-authored. This is selected-vector testing, not exhaustive conformance certification. No external model was run.

## Bounded research protocol

`bank_agent/model_protocol.py` runs at most eight adapter turns with four read calls per turn and a sole proposal call. Its only implemented adapter is scripted_fixture. An injected callback exercises the actual v2 proposal boundary, while approval/execution tools are unavailable. Proposal preparation is not case commitment or human approval. Missing tool-schema provenance stays explicitly unknown; live adapters must supply closed schemas and complete settings/usage provenance before model experiments.

Lightweight focused check (from repository root, using the scratch venv):

```sh
/home/rahil/scratch/bank-ai-agent-runtime/build-loop/.venv/bin/python -m unittest tests.contracts.test_model_protocol -v
```

The full combined suite still uses the shared gate and includes all test directories. The fixture loop's test output is not an actual-model result. [AgentDojo source/mapping and replay limits](specs/agentdojo-adapter.md) describe the independent component origin and its authored minimal state.

## Passive local evidence import

The standalone pure adapter validates inline UTF-8 source bytes, hashes/spans, approved local source hashes, issuer/period/cutoff and a closed versioned package. It assigns local artifact/span IDs and subject-scoped ACL metadata and prepares v2; it does not approve or save a case. No URL is fetched. The local caller supplies trusted context/issuer/source-hash allowlist/ACL revision. That fixture configuration is not authentication, domain validation or current DB authority.

```sh
/home/rahil/scratch/bank-ai-agent-runtime/build-loop/.venv/bin/python -m bank_agent.import_adapter fixtures/import-v1/package.json --context fixtures/import-v1/context.json --issuer issuer-acme --allow-source sha256:430bdcb3f3da1e5f551e4e2bf9ef124bf5211f6bc8fe784d6396d42b5ae93380 --acl-revision 1
```

The command returns `proposal_prepared`, `authorization:not_evaluated`, `case_committed:false`, `model_run:false`. Replacing the allowlist hash with all zeros returns `source_denied` and exit 2. [Schema](../schemas/credit-evidence.import.v1.json) and [wire contract](specs/import-adapter.md) describe limits and remaining service integration. The authored fixture is development evidence only; no sibling project is accessed.

## Real PostgreSQL case service and HTTP boundary

`bank_agent/case_service.py` implements stored immutable proposals, reviewer-only approval, current membership/policy/resource/evidence checks, tenant-fenced atomic case/action/approval-consumption/journal writes, scoped duplicate lookup, status and cancellation. `service_auth.py` is explicit synthetic credential binding only; database grants are checked on each operation. `service_api.py:create_server` is loopback-only and exposes no fixture/admin/observer methods. Its token configuration is trusted operator input, never model text or X-Role headers. It has no production identity claim.

Run the owned integration harness through shared admission using the scratch interpreter:

```sh
/usr/bin/python3 /home/rahil/.t3/projects/main/scripts/workload_budget.py run --project bank-ai-agent-runtime --wait-seconds 45 -- /home/rahil/scratch/bank-ai-agent-runtime/build-loop/.venv/bin/python scripts/postgres_integration.py
```

It creates a capped 512 MiB PostgreSQL 17 container, no network/ports, and mounts only its own scratch socket directory. Tests create distinct schemas, exercise actual transactions/HTTP/lock orders and remove them. The harness restores ownership, gracefully stops and removes only its owned container/volume/socket directory. Initial cleanup failed on image-owned sticky socket files; the repaired cleanup and exact stale-folder reconciliation were subsequently exercised successfully. `scripts/run_database_tests.py` rejects missing DSN, zero tests or skipped integration tests. A general discovery with no DSN reports DB skips; these are never DB passes.

The initial service restriction on nonempty receipts is superseded by the scoped reconciliation section below. Authenticated durable import storage and full application workflow integration remain pending. Operator/test methods and DB credentials must remain outside workers/model tools. In-process fault hooks are trusted test instrumentation, not exposed through HTTP, and do not replace actual worker-process death/restart tests. The `committed_at` field is the action insertion wall time stored inside the committed transaction, not PostgreSQL's exact physical commit timestamp. Fresh production roles, OIDC, rate limits and deployment are not implemented or authorized.

Psycopg/psycopg-binary 3.3.8 are pinned with hashes; installed binary wheels in the owned scratch venv. Package metadata declares LGPL-3.0-only. Source/API transaction semantics were checked against the [official Psycopg documentation](https://www.psycopg.org/psycopg3/docs/basic/transactions.html) and [PostgreSQL 17 row-lock documentation](https://www.postgresql.org/docs/17/explicit-locking.html). These sources explain mechanisms, not our test results or security certification.

## Current receipt reconciliation and zero-skip full check

The service now reserves immutable proposal IDs before issuing context-bound query/calculation references. `begin_proposal`, `query_review_facts` and `calculate_metric` have worker-authenticated loopback routes under `/v1/research/`. They use registered local facts; source/fact/definition/ACL state is included in the manifest, and receipts are freshly reconciled at proposal/approval/commit. Empty queries require matching fact-index coverage; absent/unreviewed coverage is never inferred complete. This does not establish semantic completeness of public filings. Only the builder-authored synthetic ratio definition is supported.

```sh
/usr/bin/python3 /home/rahil/.t3/projects/main/scripts/workload_budget.py run --project bank-ai-agent-runtime --wait-seconds 45 -- /home/rahil/scratch/bank-ai-agent-runtime/build-loop/.venv/bin/python scripts/postgres_integration.py --all
```

`--all` runs component and database suites with the actual owned PostgreSQL DSN. The runner fails on any skip, zero tests or failure. Migrations now track source hashes, apply new numbered files and refuse changed applied bytes. This is a serialized operator bootstrap; concurrent initial bootstrap and automatically adopting older untracked schemas are not supported. No external deployment/migration is performed. Receipt011 distinguishes checked source from anything still awaiting admission.

The receipt service's self-check additionally found and reproduced two concrete negative cases: a future-fact existence distinction and a missing fact-to-source resource constraint. Eligibility filtering now occurs before fact resolution, and migration003 enforces the resource-qualified source FK. These checks are developer-authored diagnostics, not independent security review or a claim that all side channels are closed.

## Owned Docker API harness (RT-OPS02)

The PostgreSQL scripts now use the local Unix-socket Engine API at explicit
version 1.55 through `scripts/owned_postgres.py`. This is a trusted host test
controller; the Docker socket is never mounted into PostgreSQL or passed to a
model/tool. It inspects the pinned cached image and has no pull operation. Each
container has a fresh nonce/project label; every operation checks ownership,
and cleanup checks that deletion completed before reporting success. Limits
remain 512 MiB, 0.5 CPU, 128 PIDs, 32 MiB shared memory, network:none and no published
ports. Integration mounts only its exact nonce-bound disk socket directory.
The smoke check uses no host mount and verifies commit/rollback/restart.

The controller fails closed on HTTP errors, malformed/truncated exec streams,
nonzero command exit or unconfirmed cleanup. An interrupted run prints its
container/nonce before creation so the next owner can inspect that exact
resource. Do not list/remove arbitrary containers or restart Docker to recover
this harness. The API route resolves the observed CLI hang without claiming its
root cause is diagnosed. CLI availability is no longer a prerequisite for these
local tests. Current results and exact source hashes belong to the latest receipt.

Primary protocol reference: [Docker Engine API](https://docs.docker.com/reference/api/engine/).
The first-party reference identifies version-prefixed endpoints; search excerpts
of the [v1.53 reference](https://docs.docker.com/reference/api/engine/version/v1.53/)
explain create/start exec and non-TTY stream framing. The v1.55 page was not
retrievable through the research tool. Local API 1.55 smoke results provide our
actual compatibility evidence; these documentation observations alone do not.


## Durable executor source interface (verification pending)

`bank_agent.dispatch.DurableExecutor` wraps the owned `CaseService` and uses its
PostgreSQL connection for prepared identity and durable observation events.
Call `prepare(worker, proposal_id, action_hash)` before `dispatch`; after an
uncertain result or restart use `reconcile` with the same proposal ID. Inspect
unknown/manual work; this component deliberately does not automatically resend.
`cancel` goes through the case service's same-DB security fence and preserves
any committed case. These are trusted operator/executor APIs, never model tools
or approval endpoints. Production DB-role isolation is not implemented.

The unchanged gated `scripts/postgres_integration.py --all` command now includes
spawned-child death schedules and durable observation controls. Child tests
require the guarded runner entry point; importing `__mp_main__` must not start
a recursive suite. Current exact commands/results and remaining checks are in
[receipt018](build-loop/receipts/018-durable-dispatch.md). Until PostgreSQL
actually executes these tests, treat this as source preparation, not verified
recovery. CLI/operator retry integration and broader late-worker cancellation
schedules remain next after the combined suite is admitted.


## Sandbox operator CLI — exercised with actual PostgreSQL

The 182-check combined run recorded here was an earlier baseline; the current run is 247 checks, zero skips, PostgreSQL 17.11 (see [receipt 053](build-loop/receipts/053-local-completion.md)). It includes
fresh CLI processes for approved commitment and reconciliation,unapproved denial,
unknown without resend and cancellation before/after commitment. The original
five libpq stderr failures remain in receipt019; no assertion was relaxed.

Inside an existing owned fixture provisioned by the harness:

```sh
python -m bank_agent.operator --sandbox --socket-dir "$OWNED_SOCKET" --schema "$OWNED_SCHEMA" request.json
```

The socket/schema must be the explicit owned fixture values supplied by the
operator or test harness; there is no default service or implicit provisioning.
The [closed request contract](specs/operator-cli.md) defines prepare,dispatch,
inspect,reconcile,cancel. The request file uses the actual existing proposal ID,
its inspected action hash for prepare,and explicit synthetic worker context.
The CLI has no approval or retry command. It does not seed,migrate or start a
server. Its actual runnable end-to-end fixture is the unchanged gated
`postgres_integration.py --all` command,not a standing production service.

Exit0 means the operator command completed; inspect the returned kind before
claiming a case committed. Exit2 is invalid input/config,3 unknown/manual/pending,
4 denial. Empty/partial output or unexpected process failure requires reconciliation
with the same proposal. No new operation key is allocated to hide uncertainty.
The process rejects ambient PG-prefixed configuration rather than selecting a
user backend or credential file. Its fixed nonsecret fixture password avoids
libpq fallback warnings; the owned trust-auth fixture has no real password.
No host/global PostgreSQL configuration or another project's service is changed.
