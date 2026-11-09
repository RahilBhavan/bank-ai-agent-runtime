# Operator CLI and passing PostgreSQL process regression

**182 checks passed**,zero skips,on runtime source `f22be5a`,PostgreSQL17.11,owned cleanup confirmed. This includes84 contract,29 unit and69 actual database/integration methods: authorization/version/expiry/idempotency races,seven child-death schedules,durable lost-reply/status/generation/cancel controls and five fresh-process operator CLI methods.

The trusted sandbox CLI offers closed prepare/dispatch/inspect/reconcile/cancel commands. It requires an explicit owned fixture socket/schema and synthetic context; it does not approve,bootstrap or automatically retry. A targeted post-input IO classification bug was reproduced then repaired. The first expanded full run passed177/182; five CLI methods failed on libpq passfile warnings. The fixture connection repair passed all assertions without relaxing stderr or behavioral checks. Failed history remains retained.

[Exact commands/results/provenance](019-operator-cli.json), [current source/config/fixture hashes](019-source-hashes.json), [IO-red Git snapshot](019-io-red-hashes.json), [PostgreSQL-red Git snapshot](019-postgres-red-hashes.json), [operator contract](../../specs/operator-cli.md). Both owned test containers/socket directories were separately observed absent. No other project/service or global configuration was changed.

S1-service/S1-races have their defined local evidence. S2 remains in progress for broader late-worker/cancellation schedules and the explicit manual/unknown recovery decision; this selected process proof is not exhaustive crash verification. Runtime,evaluation,trace,local import andFINAL-local remain. No application-model run,independent/domain/human-value validation,production readiness or10/10 claim. Builder owns code,fixtures,schedules and labels.

Next: bounded actual PostgreSQL/process late-worker/cancel checks,then remaining authorized local stages. Existing continuation,resource wait policy,model/settings and external-action gates are preserved.
