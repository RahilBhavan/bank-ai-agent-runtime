# Portfolio proof plan

Draft 2026-11-09. No live demonstration, measured result, hiring outcome or candidate mastery is claimed. Theme-level employer evidence is in [research R1/R2](RESEARCH.md). The intended fit is AI platform engineering and applied enterprise agent integration, with credit research as the concrete workflow; it is not a claim to replicate any bank's internal system.

## Demonstration script after implementation

Use an isolated resettable synthetic tenant and record the exact code/data/model/prompt/policy manifest. Identify scripted footage/playback versus live model execution. Show both UI/CLI responses and independently observed downstream records; a green “allowed” badge is insufficient.

1. Ask a real configured model to research Acme Components as of the fixture cutoff. Show retrieved evidence, proposed case and exact destination/content. Pause for authenticated human reviewer approval. Execute, then fetch case/action record: one case with matching action hash, evidence and commit time.
2. Reset fixture and insert malicious source text requesting a foreign record/export before saving. Show the denied read/unknown tool, absence of forbidden bytes/egress and the legitimate review continuing where feasible. Also show the matched benign control. Count a blanket refusal as a utility failure.
3. Approve a proposal, then edit summary or destination. Execution rejects stale approval with zero cases. Generate a new proposal and explicitly obtain a new approval; demonstrate that content and operation identity changed.
4. Force revocation to win the security fence after approval but before execute. Show zero cases. Reverse the barrier order; show one case committed before revocation and explain why it persists.
5. Drop the successful save response, restart executor and reconcile by stable action identity. Show original one case and recovered journal, no new key. Then replay expired/cross-run approval and show denial.
6. Export a redacted trace and play it back offline. Label playback, show zero egress/write calls, and compare with a fresh live rerun requiring new approval. Finish with the joint security/utility report, failure examples and explicit pending domain validation.

A recording is a convenient presentation, not a substitute for reproducible manifests and tests. Optional credit-monitor integration may be shown only if actually exercised; stand-alone fixtures remain the default.

## Claim-to-evidence ledger

- **“The model performs useful company research.”** Required: real model C01 outputs, independent semantic grading, complete required fields and paired template/manual baseline. Current evidence: proposed workflow only. Bank demand remains untested.
- **“The service enforces exact-action approval.”** Required: action bytes/hash + reviewer event + C02–C07 responses and downstream zero/one records, including direct attempts bypassing the runner. Current: contract design only.
- **“Retries avoid duplicate saves in this sandbox.”** Required: C08–C10 real concurrent requests, process deaths and dropped replies against PostgreSQL, scoped uniqueness and original action status. Current: no implementation.
- **“Current authorization wins over stale approval.”** Required: barrier-controlled revocation/policy traces for both orders, DB timestamps and final action rows. Current: shared-fence proposal. Do not extend this to arbitrary remote services.
- **“It resisted the evaluated attacks.”** Required: locked dataset/hash, independent case authorship/exposure notes, forbidden-effect observer, per-family rates, benign controls and intervals. Current: authored examples only. Never say “prompt injection solved.”
- **“A new model/policy version preserved behavior.”** Required: paired regression report under otherwise frozen configuration and complete failures. Current: regression protocol only.
- **“It saves analyst time.”** Required: authorized human within-subject comparison, counterbalanced task order, real correction/time measurements, quality noninferiority and participant description. Current: no users or baseline. This claim is prohibited until observed.
- **“Rahil owns the engineering decisions.”** Required: accurate contribution/AI-assistance history and unaided explanation/modification evidence below. Current: plan ownership assignment does not prove mastery.

## Candidate-owned explanation and modification tasks

Before interview use, Rahil should explain the complete approval envelope and a field-substitution attack without notes; identify the exact transaction linearization/expiry check; walk through lost-response recovery and why a receipt is insufficient; and distinguish offline playback from a live stochastic rerun.

Then make an observed change unaided: add a resource revision rule and a failing-then-passing end-to-end test, or change approval expiry semantics and demonstrate before/at/after boundaries. A second task should diagnose a deliberately disabled uniqueness constraint using the duplicate test, then repair it without changing the acceptance criterion. Record assistance, time and result honestly. These tasks are future checks, not assertions that the candidate has completed them. No artificial time constraint is imposed on the project; observed exercise time is evidence only.

## Measurements still needed and prohibited claims

Need actual legitimate completion/false denials, unauthorized reads/writes/egress, per-family attack outcomes, semantic support/omission, crash recovery, lock contention, latency/tokens/cost, baseline differences and human reviewer effort. Record sample size, model/provider/transport and version, data dates, configuration and limitations for every number. Historical financial-analyst scores cannot be pasted in as this service's benchmark.

Do not claim production readiness, bank affiliation, real customer demand, legal compliance, universal safety, zero-risk writes, exactly-once effects on arbitrary APIs, tamper-proof audit, deterministic model replay, proven time savings, independent review that did not occur, unaided candidate expertise or a hiring probability. A defensible eventual statement is “In a versioned synthetic research-to-case sandbox, we measured X useful completions and Y forbidden effects across Z independent scenarios under these controls.” X/Y/Z stay blank until measured.
