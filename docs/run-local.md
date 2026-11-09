# Local development and verification

Current implementation: frozen fixtures, closed v1/v2 proposal contracts, diagnostic rational calculator, selected AgentDojo component replay and bounded scripted research-to-proposal protocol. The database case service, approval gate and actual-model transports remain pending. Run from the repository root with the tested Python 3.14.7 interpreter (`.python-version`); the current fixture command uses only the standard library. No dependency install or external model is required.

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
