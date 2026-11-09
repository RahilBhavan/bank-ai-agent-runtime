# Bank AI — Agent Execution & Evaluation

**Local implementation in progress · automatic continuation enabled · 2026-11-09.**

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

Planning sources and three pinned read-only repository inspections are recorded in [research](RESEARCH.md). Proposed benchmark sizes and release thresholds remain specifications. Current implementation behavior is recorded in build-loop receipts; independent security/domain review, real-model experiments and human-value proof remain pending.

The latest component regression passed93 checks, zero skips, including the [explicit HTTP adapter profile](docs/specs/provider-adapter.md) and synthetic loopback network controls. These are protocol fixtures, not model runs. The last actual PostgreSQL regression passed117 checks on an earlier source; the current144-check tree still needs database verification. The interrupted owned scratch cleanup was reconciled through the responding local Docker API; the Docker CLI still times out. Next: restore the owned PostgreSQL harness through that local API under the same image/resource/admission limits, then finish S1 and durable recovery. See the [runbook](docs/run-local.md), [latest receipt](docs/build-loop/receipts/015-provider-component.md) and [state](BUILD-STATE.json). The existing task retains its lightweight memory-wait policy. No deadline/effort budget, paid backend usage, production identity/deployment or external-action authority is inferred. Historical receipts remain unchanged.

## Current build and evidence upgrade

The product now produces paired bank-agent release regression evidence on top of exact-action execution. [Revision 2 ledger](docs/specs/council-integration.md) tracks the council findings and parent-only corrections; [AgentDojo adapter contract](docs/specs/agentdojo-adapter.md) identifies official versus adapted/exposed component evidence. Pure v1/v2 contracts, deterministic arithmetic, scripted research-to-proposal and selected reference replay are implemented. Basic PostgreSQL/HTTP enforcement has been exercised; full workflow recovery, benchmark/model runs and independent bank/domain validation remain pending. See [build state](BUILD-STATE.json) for the resumable queue; no production readiness or 10/10 claim follows.
