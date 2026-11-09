# Local development and verification

Current implementation: S0 fixture boundary and database smoke tooling. The case service, approval gate and model runtime are not implemented yet. Run from the repository root with the tested Python 3.14.7 interpreter (`.python-version`); the current fixture command uses only the standard library. No dependency install or external model is required.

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
