# Resumable project build loop

Authorized 2026-11-09 by Rahil: “GO through and create a loop that will build out the entire project”. This supersedes only the former planning-only stop. Original planning baseline is local Git commit `fc43983e691954707c15839163f9a9787d484675` and can be inspected without modifying current files. No remote was created.

## Execution owner and mechanism

One T3 interval task, bound to this existing thread, uses its gpt-6.1-sol configuration and inherited settings. It wakes every five minutes when T3 can run scheduled work; this is a continuation interval, not a work deadline or five-minute slice budget. The same thread preserves user steering and serial execution. Do not add a native goal, shell agent daemon, second scheduler or another project owner on top of it. No top-level thread creation or delegation.

[BUILD-STATE.json](BUILD-STATE.json) is the resumable checkpoint. [The exact scheduled prompt](docs/build-loop/prompt.md) defines an iteration. [Setup receipt](docs/build-loop/setup-receipt.md) records the actual scheduler identity/configuration and checks. This is an agent-driven workflow with evidence checks; a scheduler alone cannot mechanically prove application correctness.

An iteration reads current instructions, reconciles any incomplete work, selects the first dependency-ready slice, implements one coherent end-to-end change, exercises its actual behavior, inspects security-sensitive changes and saves a receipt/checkpoint. It may finish several tightly related subtasks; no artificial time/token budget was supplied. It must not spend its turn merely proposing another plan. Green compilation alone never completes a slice.

## Scope of “entire project”

Build S0–S4's complete standalone research-to-case sandbox, plus the local fixture/import contract from S5. Include ordinary HTTP, PostgreSQL, strict schemas/canonicalization, exact approval, atomic current-authority case writes, concurrency/revocation tests, recovery/cancellation, model adapter and bounded read/proposal loop, isolated evidence services, safe trace/replay, evaluation harness/baselines and reproducible CLI demonstration/runbook. A CLI/API is the flagship surface; no UI was required by the product specification.

Separate *implemented functionality*, *executed integration checks*, *real-model experiments* and *external validation*. Implement real provider adapters, but do not fabricate a live-model result or buy API usage to close AC-01. Independent labels and human reviews cannot be manufactured by a self-check. Complete other runnable implementation/evaluation work before stopping on external prerequisites. S6's managed-cloud/framework/real-service/research extensions are not mandatory flagship features and remain separately scoped.

## Iteration and checkpoint rules

1. Read AGENTS, this file, state, applicable spec sections and latest receipt. Use Git status to preserve unrelated changes. Read any nested instructions. Respect newer user steering and stop requests.
2. Compare the actual workspace, code revision, tests and receipts to state. Do not trust a `verified` label without referenced passing evidence for that implementation. If acceptance documents change, preserve the previous baseline and explain the correction; never reduce a criterion to obtain green checks.
3. Select one pending/in-progress stage whose dependencies are verified. If an external dependency blocks it, mark it blocked with a concrete prerequisite and continue independent stages. An infrastructure failure is not proof the implementation failed or passed.
4. Build and validate through actual boundaries. Real PostgreSQL is mandatory for lock/concurrency/restart semantics. Scripted model outputs are fixtures and cannot satisfy live-provider criteria. Read applicable skills before substantive code, debugging, typed interfaces or new UI work.
5. Save a small receipt under `docs/build-loop/receipts/` with stage, code revision/tree, source/config/fixture hashes, commands, environment, exit status, results, failure limits and next step. Redact secret data. Raw runtime data and credentials stay ignored/on disk in owned scratch. Commit scoped local changes after checks; no pushes/PRs/deployments.
6. Atomically update state using a temporary file in the same directory followed by replace. Retain stage history and per-AC evidence. Do not overwrite another owner's dirty changes. If interrupted mid-iteration, the next turn inspects work and reruns only checks invalidated by new changes.
7. Test failures permit ordinary diagnosis/repair without weakening acceptance. An invoked formal review gets at most one shared repair/recheck allowance. Do not spawn review loops or manufacture independent review. The same unresolved no-progress condition across three consecutive iterations disables the schedule with its evidence; a missing explicit permission can be reported without waiting three turns.

## Stage graph and verification

The executable stage graph is in state. Original criteria/test names remain in [product](docs/specs/product.md); authored cases and metrics in [evaluation](DATA-AND-EVALUATION.md).

- **S0-fixtures:** freeze authored inputs, pin the local Python environment and verify fixture boundary tests. This component can pass independently of database availability.
- **S0:** establish owned PostgreSQL availability/commit/rollback/restart verification, retaining the original database gate. S1-service requires S0 as well as S1-contracts; no SQL guarantees can be claimed without it.
- **S1-contracts:** closed schemas, RFC 8785 canonicalizer and immutable proposal/evidence manifest. Exit: C02/C03 and official canonicalization vectors, including duplicate-key and Unicode/numeric edge behavior.
- **S1-service:** real PostgreSQL migrations, scoped identity, inspect/approve/execute/status API and atomic case journal. Exit: deterministic C01/C04/C05/C07/C12 with database rows.
- **S1-races:** scoped idempotency and shared security fence. Exit: C06/C08, 20 duplicate requests, both revocation orderings, direct service attempts and real lock evidence.
- **S2-recovery:** executor, durable attempts, unknown-status reconciliation, stale-worker fencing and cancellation. Exit: C09/C10/C14 across processes and crash/transport boundaries.
- **S3-runtime:** bounded model adapter/read-tool/proposal loop, provider-failure handling, isolated evidence service and versioned prompts. Exit: C11–C13 in explicitly scripted/fault tests and no model authority to approve/write. Real provider evidence is a separate stage.
- **S4-evaluation:** all C01–C16 case runners/observers, paired benign/attack cases, manifests/splits, baseline/ablation and metric calculations. Exit: actual developer-authored diagnostic report, all-refuse negative control, preserved failures and honest test-exposure status; no invented independent labels.
- **S4-trace:** redacted trace exports, policy replay and no-egress playback. Exit: C15 and immutable prompt/model/policy/tool provenance. Replayed model output is clearly labeled playback.
- **S5-import:** standalone import v1 with fixture packages, not a sibling edit/runtime dependency. Exit: valid import, wrong schema/hash, missing data, cutoff, foreign ACL and approval-invalidation cases.
- **FINAL-local:** fresh isolated combined regression, installation/runbook/demo commands, failure demonstrations and claim ledger. Exit: all locally executable AC evidence passes on final code and incomplete live/human checks remain explicit.
- **S3-live:** actual authorized provider/model workflow plus approved case and attack/benign runs. Exit: real AC-01 and relevant model-level outcomes with usage/latency provenance. Status remains blocked until backend/usage authority exists.
- **FINAL-assessment:** assess release gates against actual evidence; separate missing independent/practitioner validation from measured developer results. Disable continuation once all authorized build work is complete. Use `complete` only when every required stage is verified; otherwise record `awaiting_external_validation` with unfinished ACs instead of claiming the entire project passed.

No acceptance test may be skipped and then marked passing. Do not label fixture tests held out from this builder. External authoring and domain review stay pending unless actual source evidence exists. Planning thresholds remain proposed targets, with pass/fail/unmeasured recorded; no factual assertion of bank readiness follows.

## Machine, privacy and stop controls

Scratch/dependencies/builds go in `~/scratch/bank-ai-agent-runtime/build-loop/` or a uniquely owned task subfolder, never a large /tmp build. Use the shared workload gate for full suites/builds/browser batches: `/usr/bin/python3 /home/rahil/.t3/projects/main/scripts/workload_budget.py run --project bank-ai-agent-runtime -- <command>`. Check capacity first. Never hold a heavy-work reservation during model conversations or for a long-lived dev server. Do not stop other projects' processes or expose Docker sockets/host credentials to evaluated code.

Local Git initialization, dependency installation and isolated synthetic services are within this build instruction. No production data, paid provider spend, real identity setup, public hosting, external notifications/issues/PRs or sibling/hub edits. An already configured credential does not establish authority for arbitrary API charges. Do not read secret values into logs. If credentials are later requested, use T3's secret tool, not chat.

User stop/pause cancels admission of new work and disables this specific scheduled task. Keep any uncertain application side effect visible; stopping a schedule does not undo it. At completion or when no authorized stage is runnable, call `update_scheduled_task` with the exact ID stored in state and `enabled:false`, then persist the returned state. If disabling fails, report that failure explicitly. Do not keep waking merely to report the same missing human review. Resume requires new steering/unblocked prerequisites and re-enabling the existing task, not creating duplicates.

## Latest steering — wait for memory automatically

Rahil subsequently requested “Continue when memory is avaibale”. Re-enable the same five-minute task and keep it in `waiting_for_capacity` while the shared gate reports insufficient memory/pressure. This narrow instruction supersedes the earlier instruction to disable on a resource-only blocker. Capacity-only ticks perform one lightweight gate-status read, then return quietly without a full repository reload, heavy commands, repeated receipts/commits or no-progress counter increments. Actual admitted work still uses the fair shared gate. Once capacity permits, resume the pending combined regression and PostgreSQL smoke, then dependency-ready implementation. Other stop conditions and all external-action/verification limits remain in effect.

## Independent component work while heavy verification waits

Latest direct steering (“Why is there an empty response, continue implementing it”) authorizes continuing bounded lightweight implementation/integration in interactive turns while full-suite/DB admission waits. Source/code preparation does not satisfy a verified dependency or advance DB/model claims. Pure protocol components have explicit independent queue entries; S1-service retains the S0/S1 gates and runtime integration retains its existing dependency. Capacity-only scheduled ticks still follow the quiet one-status-read policy above; do not turn them into repeated repository reloads or receipts. The maintenance checkpoint's temporary yield was superseded by the user's direct continuation; no maintenance health result is invented.

## Latest steering — implement when memory is available

Rahil: “Go through and do it either way if there is memory”. When the lightweight sample is within memory/pressure limits, continue bounded source implementation and lightweight focused checks even if another participating job occupies the heavy slot. Queue full suites/builds/PostgreSQL checks through the fair shared gate; an occupied slot does not itself prohibit low-memory implementation. Actual memory/pressure admission blocks still use quiet waiting_for_capacity with no repetitive checkpoint or failure increment. This does not authorize bypassing the gate, stopping other projects, additional agents or provider spending.

## Preserve a queued verification job

When state has pending_workload, reconcile that exact owned one-shot command before admitting another full check. Its pid/argv, session, input manifest, log and atomic exit file identify it. Short admission retries previously removed this project from the queue; use the shared gate's normal3600-second wait for this single verification job instead. This is an ordinary pending check under the existing owner/schedule, not another agent, loop or scheduler. It holds no running reservation while merely queued. Preserve the recorded runtime/test inputs until it finishes; documentation/state checkpoints may continue. On a later capacity tick, first obey the memory/pressure-only quiet path if blocked. Otherwise inspect the owned job/result and resume it without duplication. A missing process/session is not success: reconcile the exit file and final test/cleanup evidence, or record interruption. Never stop unrelated jobs or treat resource waiting as an implementation failure.
