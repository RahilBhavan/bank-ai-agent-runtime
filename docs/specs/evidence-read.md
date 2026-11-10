# Scoped evidence read — local runtime boundary

`POST /v1/research/read` accepts only `artifact_id` and `span_id` identifiers under the existing worker bearer-token boundary. The service derives tenant, subject, actor, run, resource and cutoff from authenticated server state. Request fields cannot select another identity, URL or filesystem path. No fetching or arbitrary query is supported.

The same tenant security fence orders reads with cancellation/revocation. Current evidence-read permission, bound run identity, uncancelled run, resource scope, availability cutoff and source ACL are required. Hidden and missing spans return the same `not_found` response. Eligible text must match its stored UTF-8 SHA-256 digest. The canonical JSON response is bounded to 64 KiB; oversized or corrupt evidence fails closed.

The result contains kind `evidence_span`, trust label `untrusted_source`, artifact/span identifiers, revision, availability timestamp, bytes hash and body. The trust label is metadata: document text remains untrusted even when it contains instructions or claims approval. This route cannot approve or execute a case. Prior service tests separately cover proposal/approval/execute authority.

This is a bounded synthetic sandbox HTTP/service component, not a complete model runtime or an independently isolated evidence deployment. The runtime must still register only read/proposal capabilities and wire this response into its bounded loop. Trace, actual-model behavior, evaluation and independent/domain review remain separate evidence.
