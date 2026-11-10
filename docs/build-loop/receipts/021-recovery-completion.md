# Bounded S2 recovery verification

185 checks passed, zero skips, on real PostgreSQL17.11; owned cleanup confirmed. The new spawned-worker/concurrent-cancel schedule observes an actual PostgreSQL lock wait before releasing the case transaction, then asserts the original committed receipt and exactly one case/action/consumed approval/journal. Earlier death, cancellation-first, late-reply and unknown-status checks also pass.

[Exact command, revision, log hash and limits](021-recovery-completion.json); [source/config/fixture hashes](021-source-hashes.json); [manual recovery policy](../../specs/manual-recovery.md). Unknown operations are never automatically resent or given replacement keys. Manual review is an escalation state, not approval.

The defined local S2 matrix is verified on source `9294793e066688af05fbeb181d13c79dd9494cd2`; this is finite builder-authored evidence, not exhaustive crash or remote-side-effect proof. Next is S3-runtime integration. Evaluation, trace, durable import and FINAL-local remain, as do separately authorized real-model and independent/human validation. Existing continuation remains enabled.
