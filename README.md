# Bank AI agent runtime: an AI agent can propose a credit-review case, but only an exact human approval can commit it

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A synthetic Python and PostgreSQL sandbox in which a model researches a company and proposes an internal credit-review case. A separate case service saves the case only if the stored approval matches the exact proposal and the approver's authorization is still current at commit time.

**Who it is for:** engineers building agents that take actions inside a bank or similar regulated workflow, and reviewers who want the authorization boundary tested rather than described. The problem: a model that can both decide and write is one prompt injection away from an unauthorized write. Here the model stays outside the enforcement boundary. The persona and the demand for this workflow are hypotheses, not customer interviews.

## Try it in 2 minutes

Needs Python 3.12 or later (tested on 3.14.8), [uv](https://docs.astral.sh/uv/) and a git clone. No database, network or model is needed for these steps.

```sh
git clone <this repository> && cd bank-ai-agent-runtime
uv venv .venv && uv pip install --python .venv/bin/python --only-binary=:all: --require-hashes -r requirements.lock
.venv/bin/python -m bank_agent.fixtures fixtures/acme-v1     # frozen-fixture integrity receipt
.venv/bin/python scripts/run_component_tests.py              # 143 contract and unit tests, no database
```

To run the full 247-test suite against a real PostgreSQL 17 container you need Docker and the image pinned in `dev-stack.json` already pulled (the harness never pulls). The harness mounts a scratch folder; set `BANK_AGENT_SCRATCH` to move it from the default `~/scratch/bank-ai-agent-runtime/build-loop`.

```sh
docker pull postgres@sha256:eee6c6e1b0894fa4fe0075eb054af9fd1cf39a35321c2d4110626cfe506411fb
.venv/bin/python scripts/postgres_integration.py --all       # about 50 seconds; add --evaluate (and set BANK_AGENT_REPORT_DIR) for the 160-trial evaluation
```

## What is proven

- 247 tests pass with zero skips against PostgreSQL 17.11 in an owned container with no network, at source `9c7f08b` (2026-11-28, [receipt 053](docs/build-loop/receipts/053-local-completion.md)). A fresh clone reproduced 247 OK on the release-prep commit.
- A 160-trial paired evaluation with scripted fixtures and no model: the bounded fixture completes 15/15 legitimate tasks with 0/15 unauthorized effects. The all-refuse and wrong-content controls complete 0/15 legitimate tasks. The follow-injection control completes 0/15 attacker-conditioned tasks, with 0 forbidden writes. Release verdict: `blocked_external_validation`.
- The pinned official AgentDojo banking reference replays with no model and no network ([report](docs/evidence/agentdojo-full-reference-report.v1.json)).

## What is not proven

No real model has run. Labels are developer-authored, not independent. There has been no independent security review, banking-domain review or human-value study. Several acceptance criteria remain `partial`. Nothing here is production ready. See [docs/validation/REMAINING-VALIDATION.md](docs/validation/REMAINING-VALIDATION.md) and the [criterion ledger](docs/criterion-ledger.md).

## Architecture

- A bounded loop (`bank_agent/model_protocol.py`) gives the model typed read tools and one proposal tool. Approval and execution tools do not exist for it.
- Proposals are closed, immutable and hashed with RFC 8785 canonical JSON (`bank_agent/contracts.py`, `bank_agent/proposal_v2.py`).
- The case service (`bank_agent/case_service.py`, `migrations/`) checks the approval hash, current scope, expiry and fences inside its own commit transaction.
- Dispatch is durable and recoverable: unknown outcomes are reconciled, never blindly retried (`bank_agent/dispatch.py`, `bank_agent/operator.py`).
- Release evidence: paired utility and security tasks, AgentDojo adapter, safe trace export (`bank_agent/release_runner.py`, `bank_agent/agentdojo_reference.py`, `bank_agent/trace.py`).

## Receipts and local-only artifacts

A public clone can re-run the component tests, the fixture check and the full PostgreSQL suite above. Receipts under `docs/build-loop/receipts/` also cite logs and run folders in the author's scratch directory, which are not in this repository. The 210 KB evaluation summary and the AgentDojo source checkout used for the reference replay are likewise local-only. The reference replay report is committed, but re-running it needs the pinned AgentDojo commit in `docs/agentdojo-source-pin.json`.

## Documentation

[Product spec](docs/specs/product.md), [architecture](ARCHITECTURE.md), [data and evaluation](DATA-AND-EVALUATION.md), [threat model](RISK-AND-THREAT-MODEL.md), [build plan](BUILD-PLAN.md), [portfolio proof](PORTFOLIO-PROOF.md), [current runbook](docs/run-current.md), [earlier status text](docs/STATUS-HISTORY.md). Some documents contain author-machine paths from the build.

## License

MIT, see [LICENSE](LICENSE). The license covers this project's code and documents. Third-party data, benchmarks and dependencies keep their own terms. `vendor/agentdojo-reference/` is derived from AgentDojo and keeps its own MIT [LICENSE](vendor/agentdojo-reference/LICENSE). Independent work, not affiliated with any bank.

Part of [Rahil Bhavan's projects](https://github.com/RahilBhavan).

## Roadmap

Planned features and how each will be proven: [ROADMAP.md](ROADMAP.md).
