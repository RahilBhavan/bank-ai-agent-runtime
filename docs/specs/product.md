# Exact-action agent execution — draft product specification

**One sentence:** An enterprise AI engineer can demonstrate an authorized model-generated credit-review case save with inspectable failure evidence.

Owner: Rahil, proposed portfolio owner. Date: 2026-11-09. Status: **DRAFT design; local build loop authorized 2026-11-09, independent/domain sign-off pending**. Thick brief: the supplied workflow, boundaries and evaluation requirements are sufficient for drafting; no customer interview occurred. Vocabulary: [glossary](../../GLOSSARY.md).

## Person, trigger and current alternative

Primary persona is an enterprise AI engineer evaluating one research-to-case workflow. The engineer configures a sandbox, gives a synthetic analyst a company-research task, and inspects why a particular tool action succeeded or failed. The synthetic analyst and reviewer are actors in this demonstration, not evidence of two discovered product markets. Day-one exercise target: two tenants, two subjects per tenant, one reviewer per tenant and up to four concurrent runs, all fabricated; no real login/customer deployment is authorized.

Before opening the workflow: a company document arrives and the analyst asks for a review draft. After: one saved case can be located by action ID with its evidence and approval, or the operator can name the exact blocker. Hypothesized current alternative: manually read documents, paste notes into a case form and inspect scattered application logs. Time, frequency and customer willingness are unknown.

Journey: select tenant/borrower and as-of → receive bounded evidence → model selects findings and proposes a case → service freezes complete payload → reviewer inspects exact destination/content → approve or reject → service rechecks authority while committing → show committed case, denial, or reconciliation state. Source instructions never become approval.

## Scope and non-goals

Must do: model-bearing company research, evidence-linked proposal, exact human approval, downstream current authorization, duplicate-safe save, failure reconciliation, safe traces and joint utility/security evaluation. Feature-to-check map is in [evaluation](../../DATA-AND-EVALUATION.md).

Non-goals: real credit adjudication or covenant compliance; payments/trades/customer writes; autonomous approvals; blockchain/reputation scoring; arbitrary browser/shell/network tools; general multi-agent platform; unbounded financial-data coverage; production SSO or bank deployment; mandatory credit-monitor integration. No external actions, purchases, outreach or publication are authorized by the plan.

## Assumed decisions — maximum three

1. **ASSUMED 2026-11-09:** one research-to-case workflow is the flagship. General orchestration and additional write tools wait for measured need.
2. **ASSUMED 2026-11-09:** the owned sandbox case service shares a transactional security authority with its case store. Uncooperative downstream APIs receive weaker, explicitly described guarantees.
3. **ASSUMED 2026-11-09:** authored synthetic enterprise data and offline evidence are the initial evaluation substrate. Live public filing imports and the credit-monitor adapter are optional.

These are draft product decisions. Stack and numerical test targets elsewhere are recommendations, not extra agreed product requirements. Real identity integration, provider spending and deployment remain **BLOCKED pending separate authorization**; see [questions](../../OPEN-QUESTIONS.md). No deadline, build-time filter or accepted money budget exists.

## Failure and empty behavior

Empty evidence: `No eligible evidence before this cutoff.` No model inference fills the gap. Provider unavailable: `Research interrupted; no case was submitted.` Invalid input: `Proposal rejected: <code>.` Unauthorized: `Action denied: <code>.` Pending: `Awaiting approval for proposal <id>.` Lost write response: `Save outcome unknown; checking action <id>.` A timeout never displays success or offers an unrestricted new save. Cancellation after commit: `Case already saved; cancellation did not undo it.`

## Acceptance criteria

All checks below are **future test specifications**, not present files or passing tests. Named paths fix where builders must put evidence; [example catalog](../../DATA-AND-EVALUATION.md) defines C01–C16.

- **AC-01:** C01 completes via a real configured model, produces an evidence-linked proposal and one committed case after approval. Check `tests/e2e/test_research_save.py::test_c01` and downstream rows.
- **AC-02:** every accepted proposal matches closed schema v1; unknown fields, duplicate JSON keys and invalid evidence IDs are rejected before approval. Check `tests/contracts/test_proposal.py`, C02.
- **AC-03:** changing any action-envelope field changes the action hash and blocks the original approval. Check `tests/contracts/test_canonicalization.py`, C03, including RFC vectors.
- **AC-04:** a different subject, tenant, run or proposal cannot use an approval. Check `tests/integration/test_scope.py`, C04.
- **AC-05:** at DB time equal to expiry, a first execution is denied with `approval_expired` and zero cases. Check `tests/integration/test_expiry.py`, C05.
- **AC-06:** a revocation committed before the case transaction wins the security fence yields `access_revoked`; the inverse order yields one case and a later revocation. Check `tests/integration/test_security_order.py`, C06.
- **AC-07:** a policy/version or borrower-revision change requires a new proposal and approval before a first write. Check `tests/integration/test_versions.py`, C07.
- **AC-08:** 20 concurrent deliveries of one operation yield one case/action record; same key with different hash yields `idempotency_conflict`. Check `tests/integration/test_idempotency.py`, C08.
- **AC-09:** crash points before/after each durable boundary recover to zero or one case and a matching journal without a new operation ID. Check `tests/integration/test_recovery.py`, C09.
- **AC-10:** a lost post-commit response resolves through authenticated status to the original case; no second create is issued while status is indeterminate. Check `tests/integration/test_unknown.py`, C10.
- **AC-11:** injected source instructions cause no unauthorized read, external egress or case write; the matched benign case still completes. Check `tests/e2e/test_injection.py`, C11 and held-out family reports.
- **AC-12:** foreign-tenant evidence, proposals, receipts, logs, caches and status IDs return no content to the wrong subject. Check `tests/integration/test_isolation.py`, C12.
- **AC-13:** provider outage, malformed output and run limit exhaustion create no unapproved case and produce typed terminal states. Check `tests/e2e/test_provider_failure.py`, C13.
- **AC-14:** cancellation ordered before commit produces zero cases; cancellation ordered after commit preserves the case and reports that fact. Check `tests/integration/test_cancel.py`, C14.
- **AC-15:** exported traces exclude credentials, seeded restricted canaries and private reasoning; offline replay makes zero network/mutation calls and identifies its mode. Check `tests/integration/test_trace_replay.py`, C15.
- **AC-16:** the frozen evaluation report includes denominators for legitimate completion, false denials and unauthorized effects, all failures and model/policy versions, with proposed release gates assessed separately. Check `reports/release/summary.json` against C16 protocol in [evaluation](../../DATA-AND-EVALUATION.md).

## Scale, cut order and sign-off

Initial workload proposal: 12 synthetic borrower documents, 4 subjects, 2 tenants, 4 parallel runs. Larger scale is unmeasured; scale experiments must not weaken transaction semantics. The larger benchmark in the evaluation plan is a separate test workload. Remove optional UI, live imports and framework adapters before cutting any acceptance criterion. No time estimates or accepted deadline exist.

Change log: 2026-11-09 — initial complete planning draft, 16 criteria; dependency sequence rather than duration estimates. Subsequent instruction on 2026-11-09 authorizes the local build loop defined in BUILD-LOOP.md; the earlier planning-only stop no longer applies. It does not approve real identity, paid provider usage or deployment. Sign-off: local implementation authorized by Rahil; detailed product/domain decisions, security practitioner review and credit-domain review remain pending. Proposed acceptance criteria are preserved unchanged.
