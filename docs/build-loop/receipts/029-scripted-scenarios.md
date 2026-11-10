# S3 scripted source/retry controls

Added paired benign/injected source scenarios through the spawned research service, separate fixture approval/commit, an actual restricted-evidence canary, followed-instruction denial controls, and explicit retry after a pre-proposal provider timeout. These actual-PostgreSQL scenarios are authored but not yet executed. They are exposed scripted fixtures, not real-model or held-out evaluation.

Two focused checks passed: a forbidden tool denies the entire batch before callbacks; and the service actually spawns in a distinct process, rejects execution before DB access, and reaps its owned child on exit. The process check uses an intentionally invalid DSN to prove no database access was needed for route denial.

The full regression command exited75 on shared admission timeout; zero database tests ran. Earlier process/query integration remains pending. Expected combined discovery is213 methods; that count is a pending expectation, not a passing result.

[Exact commands and hashes](029-scripted-scenarios.json). Next: gated full PostgreSQL regression, then remaining S3 isolation/runtime work. All AC/C proof gates remain unchanged. The existing loop remains enabled; resource waiting does not increment failure/no-progress counters.
