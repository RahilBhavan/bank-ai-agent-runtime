# Exact approval revocation and authority matrix

The previously pending **100 checks passed** on `0cb486b06d22a72d59277e470e72b8d778d81189`:75 component/auth and25 actual PostgreSQL17.11 checks, zero skips, owned cleanup confirmed. Both hidden-fact and cross-resource-source regression cases passed. This supersedes receipt011's pending verification, without altering that historical receipt.

Added reviewer-only exact-hash approval revocation through the loopback HTTP/service boundary and eight test-first authority checks. Repeated revoke/approve cannot revive approval; consumed actions are preserved. Current permissions, policy, evidence ACL and cross-run isolation have additional oracles. Source commit `5fd74ab`. **The new108-check tree has not executed:** both test-first and post-implementation300-second fair admission waits timed out before launch. No red-test result or current-source pass is claimed.

[Exact commands, source/fixture/config hashes, logs and limits](012-approval-revocation.json). Builder-authored engineering evidence only; no real model, independent security/domain review or human-value proof. All AC/C gates remain.

Next: admit the108-check PostgreSQL regression; then finish S1 expiry/authority/race coverage and persistent S2. Existing task remains enabled in waiting_for_capacity, without resource-only failure counts.
