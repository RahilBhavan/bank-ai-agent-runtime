# Cross-process cancellation and late replies

184 checks passed with zero skips on actual PostgreSQL17.11 (71 integration,113 component checks), including two new spawned-worker schedules. A cancellation committed while execution paused after its durable claim prevents case creation. A late worker reply cannot replace a newer reconciled commit. The complete projection and zero/one case/action/approval/journal counts are asserted after the child exits successfully.

Source revision `d8c77762338bbdff640c6190f68272a113b4f849`. [Commands, log hash, environment and limits](020-process-ordering.json); [source/config/fixture hashes](020-source-hashes.json). Owned isolated container cleanup was confirmed by the harness. No success was inferred from the cancelled pre-restart shell; a fresh gated full regression ran.

S2 remains in progress: next is commit-first concurrent cancellation with actual lock-wait evidence and the explicit manual/unknown recovery decision. No real-model, independent/domain review or complete-project claim. The existing continuation remains enabled.
