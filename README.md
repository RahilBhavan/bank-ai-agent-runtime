# Bank AI — Agent Execution & Evaluation

**Waiting for shared memory · automatic continuation enabled · 2026-11-09.**

Rahil requested a loop to build the project after the planning handoff. [BUILD-LOOP.md](BUILD-LOOP.md) governs current execution; [BUILD-STATE.json](BUILD-STATE.json) records resumable progress and actual checks. The documents below remain the design baseline; domain/security approval is not implied by build authorization.

An enterprise AI engineer can demonstrate a model researching a company and saving an explicitly approved internal credit-review case in a synthetic service. The trigger is a request to prepare a review after a new company document arrives. The outcome is one authorized, evidence-linked case, or a specific denial/uncertain outcome that can be investigated. The persona and workflow demand are hypotheses, not customer interviews.

Recommendation: a bounded model loop over typed read tools, immutable proposals, and a case service that checks exact approval and current authorization in its own commit transaction. Use Python, PostgreSQL, ordinary HTTP and a narrow versioned policy interface. Keep the model outside the enforcement boundary. No blockchain, reputation score or new shared platform is needed. A gateway receipt never substitutes for observing a committed case.

The flagship is standalone. A versioned evidence import may later connect the [credit monitor](/home/rahil/projects/bank-ai-credit-monitor); neither its implementation nor edits to it are required. This packet has no UI or visual artifacts.

## Read in this order

1. [Product specification](docs/specs/product.md) — persona, journey, three draft decisions, 16 acceptance criteria.
2. [Architecture](ARCHITECTURE.md) and [contract examples](docs/specs/contracts-and-traces.md) — authority, schema, commit ordering, recovery and examples.
3. [Data and evaluation](DATA-AND-EVALUATION.md) — paired utility/security tests, split design and proposed gates.
4. [Build plan](BUILD-PLAN.md) — dependency-ordered slices and exact next-build task.
5. [Threat model](RISK-AND-THREAT-MODEL.md) and [portfolio proof](PORTFOLIO-PROOF.md) — failure paths, demonstration and permissible claims.
6. [Research](RESEARCH.md), [glossary](GLOSSARY.md), [open questions](OPEN-QUESTIONS.md), [review and hashes](REVIEW.md).

## Evidence and next action

Primary public sources were read on November 9, 2026. Three existing repositories were inspected read-only at pinned commits, including selected live source via GitHub API. No repository was run. Proposed tests, benchmark sizes and release thresholds below are specifications, not experiment results. Self-checks cover packet consistency and links; security, domain and independent reviews remain pending.

The fixture foundation and immutable typed proposal contracts are implemented. Sixteen targeted contract tests passed; the combined regression and database smoke await shared capacity. The earlier nine-test fixture result predates a shared parser extraction and must be reverified at the current revision. See the [local runbook](docs/run-local.md) and [latest receipt](docs/build-loop/receipts/006-capacity-wait.md). Both pending checks again timed out before admission in the requested iteration 5 resume. Rahil subsequently requested automatic continuation when memory becomes available. The existing task now performs lightweight capacity checks every five minutes and resumes gated work when admission permits; database-backed service work still requires both checks to pass. No deadline or effort budget was supplied. The earlier planning-only stop is superseded by the new local build-loop instruction; paid provider usage, production identity/deployment and external actions keep their separate gates. [Setup receipt](docs/build-loop/setup-receipt.md) records the active schedule and checks. Planning-era integrity evidence remains at the baseline commit recorded in state.

## Current build and evidence upgrade

The product now produces paired bank-agent release regression evidence on top of exact-action execution. [Revision 2 ledger](docs/specs/council-integration.md) tracks the council findings and parent-only corrections; [AgentDojo adapter contract](docs/specs/agentdojo-adapter.md) identifies official versus adapted/exposed component evidence. Pure v1/v2 contracts, deterministic arithmetic, scripted research-to-proposal and selected reference replay are implemented. Basic PostgreSQL/HTTP enforcement has been exercised; full workflow recovery, benchmark/model runs and independent bank/domain validation remain pending. See [build state](BUILD-STATE.json) for the resumable queue; no production readiness or 10/10 claim follows.
