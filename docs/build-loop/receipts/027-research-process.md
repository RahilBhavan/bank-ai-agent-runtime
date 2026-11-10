# S3 owned research process — verification pending

Implemented a spawned synthetic research service with bounded startup and cleanup, plus an explicit server-side research-only route allowlist. Added two actual-PostgreSQL tests covering scripted preparation/current revocation, route bypass with a pre-approved proposal, separate execution authority and post-context unavailability. These database tests have **not run**.

A focused real HTTP check passed: execution returned 404 before reaching CaseService. The full PostgreSQL command exited75 after fair shared admission timed out; zero tests executed and no owned database started. This is a resource wait, not a failed implementation iteration.

[Exact commands, source/config/fixture hashes and limits](027-research-process.json). Next: admit and run the full PostgreSQL suite on revision1bc7c6a. Last passing database evidence remains receipt026 on its earlier revision. Same-UID process separation is not OS sandboxing or restricted database-role proof. The existing schedule remains enabled.
