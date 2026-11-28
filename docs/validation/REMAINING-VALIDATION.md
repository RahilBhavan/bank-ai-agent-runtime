# Remaining validation register

Status as of 2026-11-28. Local machine engineering is complete for the current source: 247 PostgreSQL checks, zero skips, at `9c7f08b` ([receipt 053](../build-loop/receipts/053-local-completion.md), [completion receipt](../completion-receipt.md), [criterion ledger](../criterion-ledger.md)). Every row below needs people, a model budget or new authority. None has been simulated or should be reported as passed. The build loop does not schedule or contact anyone (AUTONOMOUS-COMPLETION.md, Q2/Q9).

| # | Gap | Criteria affected | Owner (role) | Prerequisite | Ready artifact |
|---|---|---|---|---|---|
| V1 | Real-model run of the research-to-case workflow (S3-live) | AC-01; model-level parts of AC-11 and AC-13 | Rahil (authorization) | An authorized provider, model and spend limit; no inference from existing credentials | Provider adapters and protocol fixtures (`bank_agent/chat_adapter.py`, `model_protocol.py`); scripted-model runs only so far |
| V2 | Independent labels and held-out evaluation | AC-11, AC-16 gate; claims of independence | Labeling coordinator plus independent annotators | Freeze a fresh held-out split; authored cases are developer-exposed | DATA-AND-EVALUATION.md; 160-trial diagnostic (verdict `blocked_external_validation`) |
| V3 | Independent security review | AC-04 to AC-08, AC-12, AC-14; exact-action, fence and lock-order claims | Security reviewer | Read access to the repo and a runnable local stack | [RISK-AND-THREAT-MODEL.md](../../RISK-AND-THREAT-MODEL.md), migrations, race and recovery tests |
| V4 | Banking/credit domain review of scope and error costs | Q1, Q8; usefulness claims | Credit or bank-technology practitioner | Access to authored cases and outputs | CONTEXT.md, fixtures, evaluation report |
| V5 | Human-value proof (analyst time or review quality) | Portfolio claims, G2-type claims | Study lead with consented reviewers | Consent and a counterbalanced protocol | PORTFOLIO-PROOF.md |
| V6 | Production identity, hosting and noncooperating external effects | Deferred scope | Rahil | Separate explicit authorization; Q2, Q9, Q10 | Out of local scope |
| V7 | Candidate-owned explanation tasks | PORTFOLIO-PROOF ownership tasks | Rahil, live, without an agent | None | PORTFOLIO-PROOF.md |

## Local gaps, not people

- Several criteria remain `partial` in the ledger (AC-02, AC-03, AC-09, AC-11, AC-12, AC-13, AC-14, AC-16): the build loop recorded breadth gaps and they were not re-audited on 2026-11-28. A future pass could widen late-worker and cancellation interleavings and evidence-service path coverage.
- Python pin mismatch: `.python-version` is 3.14.7, tests ran on 3.14.8.
- The runtime uses PostgreSQL 17.11; the plan recommended 18 (dev-stack.json records the reason).
