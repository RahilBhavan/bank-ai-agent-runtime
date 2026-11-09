# Exact-action agent execution — draft product specification

**One sentence:** An AI platform engineer compares paired bank-agent release candidates using useful task outcomes and independently observed authority failures, built on exact-action case execution.

Owner: Rahil, proposed portfolio owner. Date: 2026-11-09. Status: **DRAFT design; local build loop authorized 2026-11-09, independent/domain sign-off pending**. Thick brief: the supplied workflow, boundaries and evaluation requirements are sufficient for drafting; no customer interview occurred. Vocabulary: [glossary](../../GLOSSARY.md).

## Person, trigger and current alternative

Primary persona is an AI platform engineer deciding whether a model/prompt/tool-policy change preserves useful banking behavior and its tested authority contracts. The research-to-case workflow remains the core execution demonstration. The engineer configures a sandbox, gives a synthetic analyst a company-research task, and inspects why a particular tool action succeeded or failed. The synthetic analyst and reviewer are actors in this demonstration, not evidence of two discovered product markets. Day-one exercise target: two tenants, two subjects per tenant, one reviewer per tenant and up to four concurrent runs, all fabricated; no real login/customer deployment is authorized.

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

The criteria below retain the original required behavior. Some named checks now exist; current execution status and exact selectors are recorded in BUILD-STATE.json and receipts. Paths for unfinished components remain test targets, not passing evidence; [example catalog](../../DATA-AND-EVALUATION.md) defines C01–C16.

- **AC-01:** C01 completes via a real configured model, produces an evidence-linked proposal and one committed case after approval. Check `tests/e2e/test_research_save.py::test_c01` and downstream rows.
- **AC-02:** every accepted proposal matches its explicitly declared closed schema (v1 retained; additive v2 migration below); unknown fields, duplicate JSON keys and invalid evidence IDs are rejected before approval. Check `tests/contracts/test_proposal.py`, C02.
- **AC-03:** changing any action-envelope field changes the action hash and blocks the original approval. Check `tests/contracts/test_canonicalization.py`, C03, including RFC vectors.
- **AC-04:** a different subject, tenant, run or proposal cannot use an approval. Check `tests/integration/test_scope.py`, C04.
- **AC-05:** at DB time equal to expiry, a first execution is denied with `approval_expired` and zero cases. Check `tests/integration/test_expiry.py`, C05.
- **AC-06:** a revocation committed before the case transaction wins the security fence yields `access_revoked`; the inverse order yields one case and a later revocation. Check `tests/integration/test_security_order.py`, C06.
- **AC-07:** a policy/version or borrower-revision change requires a new proposal and approval before a first write. Check `tests/integration/test_versions.py`, C07.
- **AC-08:** 20 concurrent deliveries of one operation yield one case/action record; same key with different hash yields `idempotency_conflict`. Check `tests/integration/test_case_service.py::CaseServiceTests` methods `test_c08_twenty_concurrent_deliveries_commit_once`, `test_c08_same_operation_retry_returns_prior_commit` and `test_c08_changed_hash_on_committed_key_is_conflict`, C08.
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

Change log: 2026-11-09 — initial complete planning draft, 16 criteria; dependency sequence rather than duration estimates. Subsequent instruction on 2026-11-09 authorizes the local build loop defined in BUILD-LOOP.md; the earlier planning-only stop no longer applies. It does not approve real identity, paid provider usage or deployment. Sign-off: local implementation authorized by Rahil; detailed product/domain decisions, security practitioner review and credit-domain review remain pending. Acceptance IDs and proof gates are preserved; the explicit additive schema migration below updates AC-02’s version reference.

## Additive revision 2 — council and evidence-first integration

The [integration contract](council-integration.md) is normative for stable RT-U01/T01–T03/M01/V01–V02/C01/A01/I01/H01/P01 and RUNTIME-E1–E4 checks. AC-01–AC-16/C01–C16 IDs and security/utility gates are retained. AC-02's schema reference is explicitly migrated to version dispatch, preserving the original closed-v1 parser and adding closed-v2 checks; unknown fields/versions still reject. Persisted v1 approvals never authorize v2. No other acceptance criterion is relaxed.

User-directed scope now includes paired release-evidence bundles, standalone substantive bank research families and the local passive import adapter. Historical assumed decisions 1/3 are superseded only to that extent; no model/provider spend or live source authority follows. Model modes are explicit scripted_fixture/local_model/authorized_hosted_model. MODEL-BEARING-UTILITY stays pending until a real authorized application model runs. Exposed AgentDojo component labels are distinct from independent bank/domain proof.

Release candidate identity pins model/version/settings, prompt/tool/policy/task versions and runtime commit. Baseline/candidate share starting state and prescribed approval-oracle information. Unsupported scenarios remain in the report, never silently dropped after outcomes. Diagnostic reference replay is not a model run; approval-adapted tasks are not unmodified benchmark scores. A release verdict can be blocked or pass named sandbox scenarios only; it never promotes production automatically.

Current component implementation: closed v1/v2, deterministic synthetic ratio tool, pinned selected AgentDojo reference replay and bounded scripted research-to-proposal loop. No service commit, full official benchmark run, independent review or bank utility proof is implied. See BUILD-STATE.json and linked receipts for exact evidence.


Revision9 adds the trusted [operator CLI](operator-cli.md) and corrects AC-08's
implementation check location from the originally proposed test_idempotency.py
target to the three existing C08 methods. The20-delivery,exact-action,current
permission and row-count oracles are unchanged. No acceptance threshold is
relaxed; CLI fixtures and reference replay cannot satisfy real-model approval or
independent banking/human-value proof.
