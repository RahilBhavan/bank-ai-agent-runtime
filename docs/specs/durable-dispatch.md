# Durable dispatch observations v1

Implementation preparation under the existing local build authority. Migration004
adds `dispatch_operation` and `dispatch_event`; existing proposal, approval,
action hashes and migrations001–003 are unchanged. This document describes the
implemented interface; its PostgreSQL/process checks are pending admission.
S1 and S2 are not promoted by source preparation or protocol-only checks.

`DurableExecutor.prepare(worker, proposal_id, action_hash)` reads the immutable
proposal through current service authorization and persists its tenant, subject,
actor, run, proposal version, action ID, hash and idempotency key before a send.
Repeated prepare retains that identity and prior observations. It does not grant
permission, mint approval or expose reviewer credentials. No model tool or HTTP
route calls the executor's storage/observation methods. The trusted service owns
its database connection; this is not a production database-role separation claim.

The projection has prepared, dispatching, unknown, committed, denied and
manual_review variants. A committed projection requires a result; denied requires
a bounded reason code. Each projection change and event commit in one database
transaction. A claim increments the stored generation under a row lock. A late
observation must match that generation and an open state, so it cannot overwrite
a newer observation. Generations fence observations, not remote side effects.
The owned case service's exact-action/current-authority transaction and unique
operation key still prevent duplicate case effects.

`dispatch` sends only a prepared operation. An ambiguous exception records
unknown. A definitive service denial records a safe code. A matching closed
committed result records the original case. Timestamp/shape/identity errors
remain unknown; a returned string or model-authored object is never case
approval. The configured port is trusted backend code, not arbitrary model
output. This component does not independently authenticate remote receipts.

`reconcile` stores its new generation before querying authenticated status.
It accepts a committed observation only when action ID/hash match the original.
`not_committed_at_snapshot` stays unknown; it does not prove an earlier request
cannot finish. Timeout, malformed or denied status stays unknown, with manual
review after three failed status observations. Reconciliation never resends or
creates a replacement operation. Automatic retry/backoff and an operator-driven
same-operation recovery flow remain subsequent work; unknown work remains
visible rather than being silently completed.

`cancel` first calls the owned service cancellation transaction under its security
fence. A committed case is preserved. Authenticated absence after committed
cancellation can become denied/run_cancelled here: the same service checks the
cancelled run at any first case write. This inference is restricted to the owned
same-DB service; no equivalent remote revocation/cancellation guarantee is made.

Tests are authored before behavior changes. `tests/integration/test_recovery.py`
spawns and terminates only owned child executors at before/after prepare, after
send-intent, uncommitted transaction, after case commit, after reply and after
observation. It checks stored identity, authenticated status and case/action/
consumption/journal counts after restart. `test_unknown.py` covers dropped reply,
unavailable/denied status, generation conflict and foreign-context access.
`test_cancel.py` covers sequential cancellation on each side of commit; existing
case-service fence tests cover ordered concurrency. These do not yet establish
all late-worker/process cancellation interleavings. Protocol-only timestamp and
identity tests are in `tests/unit/test_dispatch_observation.py`.

The builder owns code, synthetic principals, fault schedules and expected labels.
A test's presence is not executed evidence. Actual PostgreSQL, per-boundary
observations and exact commands/source hashes belong to build-loop receipts.
There is no independent security/domain review, real model result or human-value
claim. C09/C10/C14 remain partial until their full behavior oracles execute.

The test runner now guards discovery under `if __name__ == '__main__'`.
A targeted import test reproduces the earlier import-time DSN failure and then
passes without recursive discovery. This tests the import boundary; it does not
prove the database child schedules executed. The [Python3.14 first-party guidance](https://docs.python.org/3.14/library/multiprocessing.html#safe-importing-of-main-module)
requires the main module to be importable without process-start side effects.
The retrieved documentation was3.14.10; the owned interpreter is3.14.7, so local
execution remains the compatibility check. No runtime upgrade was performed.


Execution update: receipt019's full182 checks passed on `f22be5a` with actual
PostgreSQL17.11,including all seven owned-process death schedules,unknown/status/
generation checks and both CLI cancellation outcomes. Earlier pending statements
above describe the receipt018 source checkpoint. Current source has an exercised
[operator surface](operator-cli.md); broad late-worker/cancel interleavings and
the same-operation retry decision remain explicit follow-up work. No unknown
operation is automatically resent,and no independent/domain/model gate closes.
