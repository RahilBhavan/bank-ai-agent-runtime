# Unknown-operation recovery policy

This policy applies to the owned same-PostgreSQL sandbox executor. It grants no remote-provider or production authority.

After a durable dispatch intent, a crash, transport timeout, missing reply or authenticated status absence leaves the original operation unknown. Reconciliation uses the original proposal, action hash and idempotency key. It never sends execute or creates a replacement key. Three failed status lookups expose `manual_review`; that state is an escalation marker, not permission to retry or approval of an outcome.

The trusted operator may inspect and repeat authenticated reconciliation after restoring access or service availability. A matching authoritative committed receipt resolves to the original case. Until then, retain the operation and uncertainty. There is no retry/reset command, automatic resubmission, database editing procedure or automatic new proposal in this recovery policy. If an operator cannot obtain authoritative evidence, the operation remains unresolved.

Cancellation commits under the same tenant security fence used by the case transaction. If cancellation wins, future first writes for the cancelled run fail and authenticated absence can resolve the operation as denied. If the case transaction wins, cancellation preserves and reports its committed case. It never undoes the case or frees consumed approval. This inference depends on the owned service's shared database and current-authority check; it is not safe to transplant to an arbitrary remote service.

Observation generations reject late projection updates. They do not revoke an external side effect. Case-service authority, immutable hash binding and atomic idempotency remain the controls for effects. Tests are builder-authored finite schedules, not independent security or domain validation.
