# Durable executor source and targeted boundary evidence

Source `d0b121f` adds durable prepared identity, generation-fenced observation/events, uncertain-status reconciliation and same-DB cancellation observation. Migration004 is additive; proposal/approval bytes, previous migration bytes and AC/C gates are unchanged. Seven child-death schedules and status/generation/cancellation tests are authored, **not executed**. No automatic resend or replacement operation occurs from unknown.

Three targeted methods passed: malformed UTC timestamp rejection, matching receipt identity/closed shape with a valid positive control, and safe spawned-main import. Timestamp acceptance and import-side-effect failures were reproduced before repair. Missing-DSN CLI rejection remains active. These checks establish only their protocol/import boundaries, not database recovery or human approval.

The initial owned queued run was interrupted before launch for the runner fix. The final172-check combined command timed out after300 seconds waiting for shared admission. **Zero database/process tests ran this iteration.** The latest full historical run remains153/154 passing with the C07 fixture subsequently corrected. S1/S2 and C09/C10/C14 remain unpromoted; operator retry flow and broader late-worker/cancel schedules remain open.

[Exact commands/results/provenance](018-durable-dispatch.json), [current full source/config/fixture hashes](018-source-hashes.json), [timestamp-red Git snapshot](018-timestamp-red-hashes.json), [import-red Git snapshot](018-import-red-hashes.json), [state/failure contract](../../specs/durable-dispatch.md). Builder owns all new code,synthetic schedules and labels; no real model,independent/domain/human-value validation or10/10 claim.

Next: fair admission for the172-check actual PostgreSQL regression,repair observed failures,then continue remaining authorized local work. Existing continuation remains enabled with capacity-only quiet ticks and no resource-failure counter increment.
