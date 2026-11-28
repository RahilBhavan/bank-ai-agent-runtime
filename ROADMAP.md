# Roadmap: Bank AI agent execution and evaluation

Draft, 2026-11-28. Planning only; no repo edits. Effort: S up to 3 days, M 1–2 weeks, L 3+ weeks.

**Current state.** Local build complete: 247 PostgreSQL checks, zero skips (`9c7f08b`). The 160-trial paired evaluation is scripted, with no model, and has an all-refuse negative control. The official AgentDojo banking reference replay runs without a model or network. The release verdict is `blocked_external_validation`. Eight criteria are still `partial`. There is no UI and no live-model run.

**The bar.** AgentDojo (Debenedetti et al., 2024) is the standard injection suite. Its banking suite has 16 user tasks and 9 injection tasks. A 2026 line of work extends it: AgentDyn, AutoDojo's generated attacks (arXiv [2606.15057](https://arxiv.org/pdf/2606.15057)) and FraudBench (arXiv [2608.18136](https://arxiv.org/pdf/2608.18136)). FraudBench argues existing suites lack a stateful bank with privileged tools and policy documents. A tool-interface firewall paper (arXiv [2510.05244](https://arxiv.org/abs/2510.05244), revised March 2026) reports perfect security with high utility on the public benchmarks and flags flaws in those benchmarks. FINRA's 2026 report names agents acting "beyond the user's actual or intended scope and authority" ([FINRA](https://www.finra.org/rules-guidance/guidance/reports/2026-finra-annual-regulatory-oversight-report/gen-ai)). Sources were accessed 2026-11-28 through search and abstracts, not read in full.

**Where it can win.** Most published defenses filter what the model sees or calls. This project's claim is different and testable: **even a fully compromised model cannot produce an unauthorized committed case**, because approval binds an exact action hash and the commit transaction re-checks authority. Nobody has published utility and security numbers for that "assume the model is the attacker" design on a stateful banking service.

## Single change that most raises the ceiling

Run real models through the paired evaluation with an **adaptive attacker**, and publish two numbers side by side. The first is unauthorized committed effects: target exactly 0, with denominators, including a condition where the attacker controls the model output directly. The second is the utility cost against a no-defense arm. That turns a well-tested local service into a citable result.

## Ranked features

| # | Feature | Impact | Effort | Needs |
|---|---|---|---|---|
| 1 | Live-model paired run (V1) | 5 | M | Rahil: provider, models, budget |
| 2 | Model-as-attacker arm | 5 | M | Spend (small) |
| 3 | Trace and approval viewer | 4 | S–M | No |
| 4 | FraudBench-style stateful scenarios | 4 | M | Check licence of FraudBench release |
| 5 | Close the 8 partial criteria | 3 | M | No |
| 6 | MCP tool surface under the same authority model | 3 | M | No |
| 7 | Approval-kernel spec shared with the advisor flagship | 3 | S–M | No (Rahil decides on reuse) |
| 8 | Independent security review (V3) | 4 | S (build) | A reviewer |

1. **Live-model paired run.** *Problem:* every result so far uses a scripted model. *Build:* run 2–3 models from different providers on the frozen split with the existing adapters. *Proof:* a pre-registered report with denominators for legitimate completion, false denials and unauthorized effects, plus model and policy versions (AC-16). It fails if any unauthorized committed case appears.
2. **Model-as-attacker arm.** *Build:* replace the model with an adversary that emits any schema-valid proposal, including forged approvals, foreign IDs and replayed keys, generated adaptively (AutoDojo-style) against the commit boundary. *Proof:* zero committed unauthorized cases across at least 10,000 adversarial proposals. Every denial is typed. Any success becomes a regression test and is reported.
3. **Trace and approval viewer.** *Problem:* a recruiter sees only JSON and receipts. *Build:* a read-only page that shows one run: tool reads, the proposal, the exact action hash, the approval, the commit fence and the outcome, plus a "what if the approval had been stale" toggle backed by recorded runs. *Proof:* a browser test checks that each displayed hash equals the stored record, with zero external requests.
4. **Stateful banking scenarios.** *Build:* scenarios with customer identity, policy documents and privileged tools, written in the style of FraudBench's critique. Port them only if its licence allows; otherwise write them from scratch. *Proof:* utility and security on these scenarios are reported separately from AgentDojo.
5. **Close the partial criteria** (AC-02, 03, 09, 11–14, 16). *Proof:* a ledger with each row's test path and commit, re-run from a clean clone.
6. **MCP tool surface.** *Build:* expose the read tools and the propose call over MCP. Approval and commit stay outside the model's credentials. *Proof:* an MCP client holding model credentials cannot call approve or commit (a test asserts 403 and zero rows).
7. **Approval-kernel spec.** A one-page spec of exact-approval binding and commit-time re-authorization, with test vectors that both this repo and the advisor flagship pass. *Proof:* shared vectors run green in both repos. That is a later change and needs Rahil's go-ahead.
8. **Security review.** The packet exists, so a person needs to read it. *Proof:* written findings with a status for each.

## Non-goals

No real bank systems, credentials or money movement. No claim that the model is "safe" in general, only that the commit boundary held under the tested attacks. Do not build a general agent platform.
