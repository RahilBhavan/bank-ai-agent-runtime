# Status history

Purpose: the README text as it stood on 2026-11-28 before the public-release rewrite, kept for its provenance. Current status is in [README.md](../README.md) and [docs/validation/REMAINING-VALIDATION.md](validation/REMAINING-VALIDATION.md). Relative links below were adjusted on 2026-12-24 to resolve from this folder, and one link to an unpublished sibling project became plain text; the wording is otherwise unchanged.

# Bank AI — Agent Execution & Evaluation

**Local build complete; external validation pending · 2026-11-28.**

Rahil requested a loop to build the project after the planning handoff. [BUILD-LOOP.md](../BUILD-LOOP.md) governs current execution; [BUILD-STATE.json](../BUILD-STATE.json) records resumable progress and actual checks. The documents below remain the design baseline; domain/security approval is not implied by build authorization.

An enterprise AI engineer can demonstrate a model researching a company and saving an explicitly approved internal credit-review case in a synthetic service. The trigger is a request to prepare a review after a new company document arrives. The outcome is one authorized, evidence-linked case, or a specific denial/uncertain outcome that can be investigated. The persona and workflow demand are hypotheses, not customer interviews.

Recommendation: a bounded model loop over typed read tools, immutable proposals, and a case service that checks exact approval and current authorization in its own commit transaction. Use Python, PostgreSQL, ordinary HTTP and a narrow versioned policy interface. Keep the model outside the enforcement boundary. No blockchain, reputation score or new shared platform is needed. A gateway receipt never substitutes for observing a committed case.

The flagship is standalone. A versioned evidence import may later connect the credit monitor (a local sibling project, not published here); neither its implementation nor edits to it are required. This packet has no UI or visual artifacts.

## Read in this order

1. [Product specification](specs/product.md) — persona, journey, three draft decisions, 16 acceptance criteria.
2. [Architecture](../ARCHITECTURE.md) and [contract examples](specs/contracts-and-traces.md) — authority, schema, commit ordering, recovery and examples.
3. [Data and evaluation](../DATA-AND-EVALUATION.md) — paired utility/security tests, split design and proposed gates.
4. [Build plan](../BUILD-PLAN.md) — dependency-ordered slices and exact next-build task.
5. [Threat model](../RISK-AND-THREAT-MODEL.md) and [portfolio proof](../PORTFOLIO-PROOF.md) — failure paths, demonstration and permissible claims.
6. [Research](../RESEARCH.md), [glossary](../GLOSSARY.md), [open questions](../OPEN-QUESTIONS.md), [review and hashes](../REVIEW.md).

## Evidence and next action

Planning sources and three pinned read-only repository inspections are recorded in [research](../RESEARCH.md). Proposed benchmark sizes and release thresholds remain specifications. Current implementation behavior is recorded in build-loop receipts; independent security/domain review, real-model experiments and human-value proof remain pending.

The current combined regression passed 247 checks against PostgreSQL 17.11, zero skips, with owned cleanup confirmed (source `9c7f08b`, 2026-11-28; [receipt 053](build-loop/receipts/053-local-completion.md)). The same run produced a 160-trial developer-authored paired evaluation (scripted fixtures, no model) with an all-refuse negative control, a wrong-content control and a follow-injection control; its release verdict is `blocked_external_validation`. The pinned official AgentDojo banking reference replay also ran with no model and no network ([report](evidence/agentdojo-full-reference-report.v1.json)). These are builder-authored synthetic checks, not actual-model, independent banking or human-value proof. The remaining human and external work is in the [remaining validation register](validation/REMAINING-VALIDATION.md). See the [runbook](run-current.md) and [state](../BUILD-STATE.json).

## Current build and evidence upgrade

The product now produces paired bank-agent release regression evidence on top of exact-action execution. [Revision 2 ledger](specs/council-integration.md) tracks the council findings and parent-only corrections; [AgentDojo adapter contract](specs/agentdojo-adapter.md) identifies official versus adapted/exposed component evidence. Pure v1/v2 contracts, deterministic arithmetic, scripted research-to-proposal and selected reference replay are implemented. Basic PostgreSQL/HTTP enforcement has been exercised; full workflow recovery, benchmark/model runs and independent bank/domain validation remain pending. See [build state](../BUILD-STATE.json) for the resumable queue; no production readiness or 10/10 claim follows.

Current AI execution decisions: [autonomous completion contract](../AUTONOMOUS-COMPLETION.md) (2026-11-10), including question dispositions, no-spend fallbacks and evidence-based stopping rules.
