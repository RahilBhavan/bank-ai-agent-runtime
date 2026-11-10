# Scoped evidence read

189 checks passed with zero skips on PostgreSQL17.11, including four new service/HTTP methods. The runtime now has an authenticated read endpoint enforcing current membership/permission, run identity, cancellation, resource, cutoff, source ACL, body hash and a 64 KiB response bound. Hidden and missing spans return the same response; request fields cannot supply another identity or a URL.

[Exact command, source revision, results and limits](022-evidence-read.json); [source/config/fixture hashes](022-source-hashes.json); [read contract](../../specs/evidence-read.md). Harness confirmed owned cleanup. No global configuration or external service changes.

S3 remains in progress. Next is bounded model-loop integration with these read/proposal capabilities. No actual-model, independent/domain review or project-completion claim. Existing continuation stays enabled.
