# Bank AI — Agent Execution & Evaluation

## Continuation efficiency update — November 10, 2026

Rahil requested implementation of the token-efficiency fixes. The existing owner-bound
schedule now receives deduplicated readiness webhooks from a deterministic local watcher;
it is no longer a five/30-minute model poll. Older interval metadata in BUILD-STATE.json
is historical and must not recreate an interval schedule. Read the preserved contract
at `/home/rahil/.local/state/agent-efficiency/runtime/contract.md` and use
`python /home/rahil/.t3/projects/main/scripts/agent_efficiency.py context --project runtime`.
Checkpoint canonical project state, then `checkpoint --project runtime` through that
same script before returning. Reconcile exact pending processes/results; never replace
them because a session handle is absent. Do not model-poll progress or capacity. Use
native T3 completion notifications, with one bounded recovery read only when needed.
No-progress continuation is refused. Same owner/model, build scope, review authority,
repair limits, workload gate and external-action restrictions remain in force. The
current T3 update API has not persisted fresh-session mode; do not claim it is active.

This is a separate user-authorized T3 planning project. Read BRIEF.md and CONTEXT.md before work. Follow /home/rahil/.t3/projects/main/AGENTS.md for global safety, provenance, scratch, design routing and machine efficiency; its hub-specific runtime/issue rules do not make this project the hub. Do not edit the hub or sibling projects.

## Current authority — build loop authorized November 9, 2026

Rahil superseded the planning-only stop with: “GO through and create a loop that will build out the entire project”. Local implementation, project dependencies, isolated synthetic services/tests and a T3 continuation schedule bound to this existing thread are now authorized. Follow BUILD-LOOP.md and BUILD-STATE.json. The original BRIEF.md and planning review remain historical evidence, not a current prohibition on building.

Build the complete standalone sandbox flagship and a fixture-based optional evidence-import adapter. Preserve AC-01–AC-16, the exact-action authorization boundary and real PostgreSQL race/recovery checks. Research extensions in BUILD-PLAN S6 remain separate scope; no generic platform or speculative UI is required. Do not silently weaken tests or treat scripted providers as real model evidence.

Use one owner on gpt-6.1-sol with inherited settings; no new top-level threads, delegation or replacement model. The user authorized this build loop, not recurring unrelated work. Checkpoint each coherent slice with code revision, checks, evidence and next action. Continue eligible work when one stage is blocked. Disable the schedule when finished, on user stop, or when no authorized work remains; report genuine external blockers without inventing success.

No real payments/customer data, production identity setup, paid provider purchases/API spend, deployment, publishing, external issues/PRs, messages, or sibling/hub edits. Existing provider access is not assumed. Implement provider adapters and deterministic tests first; actual live provider execution requires a separately authorized backend. Independent security/domain reviews remain pending unless actually obtained. Keep unresolved decisions and unmeasured claims explicit.


Latest user steering: “Continue when memory is avaibale”. Temporary shared resource admission blocks use the existing task's lightweight `waiting_for_capacity` mode and do not disable or increment implementation-failure counters. Resume automatically through the shared gate when admitted. This narrow exception supersedes the earlier stop-on-resource-block wording; other boundaries remain unchanged.

## Autonomous completion update — 2026-11-10

Rahil requested written assumptions so AI can complete the projects without routine human interaction. Read [AUTONOMOUS-COMPLETION.md](AUTONOMOUS-COMPLETION.md) before resuming. It resolves local build choices and separates external validation from machine work; preserve existing acceptance, product review/approval controls, owner/model, resource policy, repair limits and actual evidence. Do not ask again for routine choices resolved there.
