# Explicit HTTP provider component and recovered owned cleanup

**93 unit/protocol checks passed**, zero skips, on source `98901fa`. The adapter supports explicit local/hosted target identities, native function-call correlation, pinned model/schema/settings/instruction roles, exact wire hashes, typed provider failures and bounded child HTTP communication. Synthetic loopback fixtures remain `protocol_test`, never model runs. Current official documentation was opened and structurally checked; live selected-backend compatibility remains unproved.

Observed/corrected: timeout status was incorrectly wrapped as unavailable; null response choices escaped typed failure; literal-loopback server startup hung in reverse DNS. The receipts retain failing inputs/stacks and passing controls. Full source/hash/command details: [receipt JSON](015-provider-component.json), [current manifest](015-source-hashes.json), [null-regression red manifest](015-null-red-hashes.json). Current primary-source notes and limitations are linked in the [provider contract](../../specs/provider-adapter.md).

The Docker CLI still times out, but the local daemon API responds (v1.55) and the pinned image is cached. Its exact owned interrupted container was absent at inspection; only its nonce-bound scratch path was removed. No shared service restart, other-project cleanup or host DNS change occurred.

The latest actual PostgreSQL pass remains117 checks on earlier source. **Current144-check DB regression is pending**; component tests do not substitute for it. Next: implement the [owned harness fallback task](../../../BUILD-PLAN.md) through the same gate/limits,then finish S1 and durable S2. Existing task stays enabled; no real-model,domain,independent review,production or10/10 claim.
