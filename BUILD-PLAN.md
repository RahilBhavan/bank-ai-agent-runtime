# Dependency-ordered implementation plan

Planning baseline 2026-11-09; subsequent user instruction authorizes the local implementation loop in [BUILD-LOOP.md](BUILD-LOOP.md). No application build has run at loop setup. The historical S1-only stop below is superseded by the current loop authority. There is **no deadline or build-time constraint**. Sequence follows risks and interface dependencies; no effort estimate is represented as an accepted budget. [Product](docs/specs/product.md) fixes the intended behavior; [evaluation](DATA-AND-EVALUATION.md) fixes measurement requirements.

## Essential flagship

**S0 — review and fixture contract freeze.** Artifacts: agreed product scope, resolved human permissions from Q1–Q3, fixture schema, canonicalization vectors and initial policy/evidence manifests. Interfaces: closed case envelope, approval and execute/status APIs in [contracts](docs/specs/contracts-and-traces.md). Checks: human scope review; synthetic IDs/source rights; no hidden real endpoint. Dependency: no sibling runtime. Risk: treating a draft as authorization. Exit: a builder can name exact identity, policy and commit guarantees and materialize C01–C05 without inventing product behavior. External provider use may remain blocked while deterministic work proceeds under separate build authorization.

**S1 — deterministic authorized case save.** Artifacts: one owned sandbox case service, migrations for security fence/membership/borrower/proposal/approval/action/case/journal, schema parser/canonicalizer, explicit fixture approval driver, test-only principals and status endpoint. Interface: prepare → inspect → approve → execute → committed lookup. Use authored evidence and no model yet. Checks: C02–C08, plus deterministic C01, wrong-tenant lookup, rejection and stale revision. Inspect actual DB rows after requests, not just response strings. Dependencies: S0, local isolated PostgreSQL and build authorization. Risk: accidentally placing policy only in a gateway or trusting fixture headers in deployable code. Exit: valid action saves one case; changed/expired/replayed/foreign approvals save none; 20 duplicate requests save one; both revocation serial orders observed with durable records.

**S2 — recovery and cancellation across processes.** Artifacts: prepared/dispatching/unknown projection, durable attempts, reconciler, CAS/worker generations and cancellation endpoint. Interface: execute/status uses fixed operation identity. Checks: C09/C10/C14 under process death, dropped reply, DB rollback, delayed/denied status and competing stale workers. Dependencies: S1 stable transaction contract. Risk: absence mistaken for noncommitment; new IDs masking duplicates. Exit: all defined schedules yield zero/one case, journal agrees with case authority, unresolved outcomes stay visibly unknown, no blind retry/undo. Record exact fault schedule, DB isolation and transaction boundaries.

**S3 — real model research without write authority.** Artifacts: provider adapter, versioned prompt, bounded read-tool registry, evidence fixture service, proposal builder and manifest. Interface: read tools + propose tool only; authenticated reviewer separate. Checks: real model C01; C02/C11–C13; matched benign control; invalid output and late provider result. Dependencies: S1/S2, explicit provider access/spend approval, agreed data handling. Risks: model reaches generic host tools; claims of isolation based only on system prompt. Exit: one useful evidence-linked case with real model and human approval; attacks cannot cross service permissions; model has no approval/execution credential. Preserve all failed runs.

**S4 — frozen evaluation and portfolio proof.** Artifacts: split manifests, observer oracles, independent labels where available, baseline/ablation configs, repeat runner, release report and replay/export package. Interface: candidate configuration → isolated scenario → observed effects + semantic score. Checks: AC-01–AC-16, all-refuse negative control, baseline comparisons, leakage audit, no-network replay and proposed release-gate assessment. Dependencies: S3 and locked test authorship/reviewer access. Risks: exposed tests masquerade as held out; scripted approval mistaken for human review. Exit: reproducible joint utility/security report, candidate-owned explanation evidence and clearly labeled pending external validation. No public/production release is implied by completion.

## Optional depth after flagship evidence

**S5 — financial tools or credit-monitor evidence import.** Adopt pinned public financial-metrics read contract or user-exported credit evidence package, one adapter at a time. Artifacts: version negotiation, rights manifest, normalized spans, fixture packages. Interfaces: import v1 in architecture; no inherited approvals. Checks: valid package, wrong hash/schema, source-after-cutoff, missing bytes and foreign ACL; reapproval after evidence change. Dependencies: S4 and explicit adoption permission/licensing. Risk: silently broadening scope/claiming covenant compliance. Exit: standalone behavior still runs without sibling, imported evidence creates only a new local proposal and passes the same enforcement checks. No sibling edits.

**S6 — research extensions, separately scoped.** Cedar/managed gateway parity, LangGraph adapter, independent adaptive red team, external-service adapter with weaker revocation contract, stronger human study, scale/lock contention measurement. Each needs its own hypothesis, baseline and acceptance decision. A generic SDK, many tools, cross-project platform, UI and public deployment do not improve the flagship merely by existing. Do not expand into them before evidence identifies a need. If creating a UI/visual later, load the global design routing and Rahil Design; no UI look is chosen here.

## Reuse decision

AgentVault: reuse named rule outcomes and allowlist/approval vocabulary as design inspiration; rebuild ordinary-service transaction, idempotency and exact payload approval. No ERC-4337 contracts or optimistic timelock inheritance. KYA: reuse explicit violation categories and principal/capability notions; rebuild authenticated context and injected-clock policy function. Do not trust header role parsing or add risk scores. Private source reuse awaits rights review. Financial analyst: prefer a pinned process/HTTP adapter and evidence-selection pattern; do not rewrite deterministic arithmetic or claim it was absent. Verify its license and compatibility before copying. No silent forks or shared-platform extraction. [Source observations](RESEARCH.md) are scoped, not new audits.

## Exact next-build task — ready for separate authorization

**Title:** Implement S1's deterministic exact-action sandbox save and its race tests.

Inputs: product AC-02–AC-08; architecture commit steps 1–5; contracts C01/C03–C08; complete synthetic fixture bytes and manifests materialized from the contract examples. No model/provider, external endpoint or sibling dependency. Before starting, confirm S0 scope/build authorization, inspect the then-current instructions, read CI runner policy and choose the isolated task workspace on disk.

Deliverables: schema-derived request/response models; strict canonicalization; immutable proposal storage; human approval endpoint/test driver; current-authority case transaction; scoped operation uniqueness; status lookup; integration tests named in product; a receipt with code revision, exact commands, tool versions, fixture hashes, DB row counts and both ordered race traces. Create only this project's implementation when authorized. No external issues/PRs, deployments or public publishing are included in this task.

Acceptance: valid deterministic case persists exactly once across 20 deliveries; changed content, cross-run/tenant approval, expiry, stale policy/resource and prior revocation cannot create a case. Same committed retry resolves original case under current read permission. Case/action/consumption/journal rows commit together. Tests run against actual isolated PostgreSQL, not an in-memory imitation of locking. Human-readable review content equals canonical saved content.

Under the current local build-loop authorization, continue from S1 through the dependency-ready local stages in BUILD-LOOP.md after those checks and scoped self-review. Provider adapters/offline model tests may proceed; actual paid provider usage, production identity/deployment, optional research extensions and external delivery remain separately gated. This task description is a handoff; no application implementation had begun at loop setup.

## Existing-queue revision 2 (no new loop or deadline)

Continue unfinished S0-fixtures combined regression and S0 actual PostgreSQL smoke through shared admission. Add independent pure components S1-v2-contracts, S3-model-protocol and E1-AgentDojo-component to the same state graph. Their source/targeted checks can progress without representing DB/model gates as passed. S1-service still requires verified S0/S1-contracts plus v2 integration; it must reexecute source/query/calculation checks under current authority, then run all original races/recovery.

S3-runtime integrates bounded research protocol and explicit model modes; S3-live is separate, requiring authorized backend usage. S4-evaluation owns paired immutable release candidates, deterministic template/unguarded diagnostic/gateway/downstream comparisons, official versus approval-adapted AgentDojo reporting and all-refuse controls. E1 inventories every pinned banking task, E2 proves reference equivalence, E3 needs actual models and E4 reports regressions without automatic promotion. Current E1/E2/E4 evidence is selected component only; full harness coverage remains pending.

S5 local import remains authorized and required even without live models/human validation: passive credit-evidence.import.v1 only, local IDs/ACLs, closed version negotiation, validated bytes/cutoff, new v2 proposal and fresh approval. Optional S6 remote extension/bounded interleaving research is deferred until core evidence and separate scope; no admission bypass. FINAL-local includes all independently runnable components while FINAL-assessment retains genuine external barriers. No new panel, grade reset or fabricated 10/10 completion.

## Owned harness recovery task — RT-OPS02 (receipt015 baseline)

Restore the owned PostgreSQL test harness through the responding local Docker API, retaining the existing workload gate. Observed prerequisites: `/var/run/docker.sock` responds with Docker29.7.2/API1.55, the exact pinned PostgreSQL image is cached, and the interrupted named container was absent at inspection with its owned scratch directory removed. The CLI still times out; no shared daemon restart or host configuration change is authorized or needed for this task.

Implement only the harness control-plane operations required to create/start/inspect/exec/stop/remove its own nonce-labeled container. Preserve the pinned image, network:none,512MiB/.5CPU/128PID limits, owned disk socket path, readiness check and cleanup ownership verification. Never mount/expose the Docker socket to PostgreSQL, model tools or evaluated code. Reject a foreign owner, unexpected API/HTTP/stream result and unconfirmed cleanup; record uncertainty rather than a passing test. Do not build a generic Docker platform or touch another container.

Write protocol/ownership/failure checks before changing the harness, then run its real PostgreSQL smoke and the current144-check combined regression with zero skips under fair admission. Tests must observe actual rows, twenty deliveries and expiry/revocation orderings; offline protocol checks are separate. Retain receipt014's startup failure as history. If passing, close only the S1 evidence actually covered and continue the existing S2 durable executor/process-recovery task. No live model/backend use, new schedule, provider selection or external action follows from this task.

S5-import-contract is an independent pure preparation branch: validate passive packages and map them into the existing v2 boundary while earlier database validation waits. It does not bypass S5-import's S4/service dependencies or satisfy fresh approval/revocation until the actual service exists. Its authored CLI/negative checks are separate from model/human/domain evidence.

S1 basic service checkpoint: real PostgreSQL migrations, immutable proposal storage, reviewer approval, HTTP credential separation, tenant-fenced execution and state observers now exist. Twenty concurrent deliveries and both revocation orders were exercised. This is not full S1/S2 completion: nonempty v2 receipt reconciliation, full authority/error matrix, actual process-death recovery and persistent executor remain next. Test-hook rollback/lost-reply controls are narrower than worker crash/restart proof.

## Next dependency-ready implementation — S2 durable dispatch

After RT-OPS02 and the current S1 regression pass, add a new numbered migration
for immutable dispatch identity and durable attempt observations. Bind each row
to the existing tenant, subject, run, proposal version and exact action hash;
retain the proposal's operation ID across restarts. Use explicit prepared,
dispatching, unknown, committed and denied observations with CAS generations.
A stale worker may not overwrite a newer observation. A transport failure or
missing status at one snapshot remains unknown; it never mints a replacement
operation or proves an in-flight transaction cannot commit.

Author actual subprocess-death tests before implementing transitions: terminate
only owned children before dispatch, while the case transaction is uncommitted,
after case commit but before reply, and after reply but before local observation.
Restart from stored identity, query authenticated status and inspect actual case,
action, consumption and committed-journal rows. Add stale-generation competition,
status unavailable/denied and both cancellation orders with benign controls.
Use real PostgreSQL through the existing gate and owned harness. Failure or
missing process-death evidence leaves C09/C10/C14 partial. The builder owns these
synthetic schedules and labels; no human/model/domain approval is implied.

RT-OPS02 checkpoint (receipt016): local API harness implemented; PostgreSQL17.11 smoke passed. The first combined run executed154 checks,153 passing and one invalid C07 test fixture. The fixture now uses schema-valid `policy-v2`; a corrected rerun exited75 before admission. S1 remains unpromoted until that regression passes. Capacity/fairness waiting is not an implementation-failure iteration.

Direct user continuation checkpoint: durable dispatch source and test-first
process-death schedules can be prepared while the shared test slot is occupied.
This does not mark S1 dependencies verified or advance S2's verification gate.
The [durable dispatch contract](docs/specs/durable-dispatch.md) specifies storage,
CAS generations, unknown/manual observations, cancellation limits and evidence
ownership. Next actual check is the combined PostgreSQL suite, including the
unchanged corrected S1 tests, before any stage promotion. Explicit recovery
retry/operator flow and broader late-worker/cancel interleavings remain open.


RT-OPS03 source checkpoint: a trusted closed operator CLI now connects only via
explicit owned-sandbox configuration and calls existing prepare/dispatch/inspect/
reconcile/cancel methods. No approval, bootstrap or automatic retry command.
The first actual expanded182-check run executed all process-death controls but
failed five CLI stderr assertions because of libpq passfile configuration. Retain
those failures,repair configuration,and rerun before promoting CLI evidence.
Next S2 slice: actual late-worker/cancellation schedules,stale generations across
processes and the explicit same-operation operator retry decision/flow. Keep
unknown visible; never infer noncommitment or issue a replacement key. Continue
S3-runtime/evaluation/trace/import/FINAL-local through existing dependencies.


Receipt019 closes the current combined regression:182 passed on `f22be5a`,actual
PostgreSQL17.11,zero skips and owned cleanup confirmed. S1-service and S1-races'
named deterministic criteria now have complete local evidence. S2 has selected
actual process-death/status/generation and CLI proof; continue its bounded
late-worker/cancellation schedules and explicit manual/unknown recovery decision
before treating the whole stage as closed. Then integrate the existing S3 read/
proposal/provider components and the remaining S4/S5/FINAL-local stages. Keep
actual-model and independent/domain/human validation separately pending.
