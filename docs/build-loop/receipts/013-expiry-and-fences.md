# Exact expiry and approval-fence evidence

**117 checks passed**, zero skips, on source `d42c6eb`:75 component/auth plus42 actual PostgreSQL17.11 checks. Owned container/socket cleanup confirmed. The prior108-check approval-revocation revision also passed.

Added a narrow final-time query seam. The default service still reads PostgreSQL `clock_timestamp()`; only the test subclass queries an isolated DB clock table. Tests cover expiry minus1ms/equality/plus1ms, issuance equality/before issuance, reapproval without extension, and a default-wall-time positive control. Two new approval-fence schedules observe actual database lock waits and verify zero/one consistent committed rows. The revoke-first schedule uses privileged synthetic operator SQL; reviewer/API authorization is checked separately.

The115-check test-first run had two positive-control errors before the clock seam was wired. This exposed missing test-clock integration, not a production expiry bypass. [Exact commands, full code/fixture/config hashes, logs and limits](013-expiry-and-fences.json). All fixtures/oracles were authored by this builder; no model/domain/independent review proof is claimed.

AC-05's specified exact-expiry behavior is verified for this revision. Full S1 scope/version/error-code coverage and S2 durable process recovery remain next, followed by the remaining authorized local stages. Existing task remains enabled; no stage or project completion claimed.
