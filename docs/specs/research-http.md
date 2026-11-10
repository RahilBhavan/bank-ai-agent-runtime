# Synthetic research HTTP port

`ResearchHTTPPort` is a trusted host component configured explicitly with sandbox=true, literal127.0.0.1, TCP port, synthetic bearer token and0.1–10 second timeout. It discovers no environment credentials or proxy, follows no redirect and makes no automatic retry. The token remains in host memory/headers, not the model prompt/history or returned attempt summary. HTTP loopback is not production authentication or server identity; the service token registry is synthetic trusted configuration.

Only begin, evidence read, calculation and proposal routes are exposed. The caller passes worker=None: identity comes from the server's token registry and current PostgreSQL checks, never a model-selected worker/request identity. The port has no approve/execute API. Server-side authority remains mandatory even for a caller that bypasses this convenience interface.

Requests and responses are bounded to64KiB. Response reading uses the remaining configured time budget, not a fresh timeout for each chunk. Socket/HTTP/invalidJSON failures are content-free transport failures. Unauthorized/hidden/input-rejected requests become safe service denials. Non200 responses, including redirects, are not treated as successes. Each request uses a fresh connection and closes it in finally. The adapter still needs its separately authorized backend; this component grants no model/provider usage.

An interrupted proposal reply is not automatically resent: research returns a typed failure, and durable dispatch cannot begin from an unobserved proposal ID. Future lifecycle reconciliation for orphaned preparation must retain uncertainty rather than infer no preparation occurred. This component is an HTTP boundary, not proof of OS/process isolation: model/runner and evidence server processes still require isolated wiring in the next slice. No production TLS/SSO or deployment is implied.

## Owned research process

`research_service_process` uses multiprocessing spawn to create a fresh service process with its own CaseService and synthetic token digest registry. The trusted host supplies an already migrated fixture DSN/schema and worker binding; the yielded runner interface contains only the HTTP port. Configuration is passed in process startup memory, never command arguments or model messages. Startup has a ten-second readiness bound and cleanup terminates/joins only the child created by this context, escalating to kill if necessary. This service is scoped to the context, not installed as a daemon.

The child enables the server's explicit research-only profile: POST begin/query/read/calculate/propose are the complete route allowlist. Inspection, approval, execution, status and cancellation are unavailable on this endpoint even with a valid worker token and pre-existing approval. The separate case service retains those operations and current PostgreSQL checks. Dropping an unobserved proposal reply still never causes automatic resend.

This is process separation and route isolation for trusted synthetic components, not an OS security sandbox: same-UID code can inspect host resources, the service child inherits the host environment, its DB account is not yet restricted through per-role grants, and model-runner filesystem/network egress limits remain pending. No hostile Python execution is authorized by this wiring. A child killed during a proposal may leave a prepared proposal; it cannot execute a case through the research-only endpoint.

## Fact-query runtime tool

The runtime registry now exposes `query_review_facts` using the same closed `QueryFactsRequest` as the service. Its only arguments are field and requested_period; tenant, subject, run and cutoff stay bound by trusted service context. The HTTP port maps this tool to the existing research/query route. A result includes evidence references, an explicit coverage-complete flag and a service-issued query receipt reference. Empty references with complete=false do not establish absence, and do not authorize a model to claim `not_in_eligible_evidence` in a proposal. Proposal validation remains responsible for checking receipt scope and coverage. Adding this tool changes the derived registry/schema hashes; adapters configured with an older schema hash fail preflight before reserving a new proposal.

## Bound span discovery

`list_evidence_spans({})` and POST /v1/research/list expose only the currently eligible span metadata for the server-bound borrower/cutoff/subject. The request is closed and accepts no scope override. Each row identifies artifact, span, revision, availability and **span** bytes_hash; there is no source body or claim to a whole-document hash. Metadata is labelled untrusted_metadata. The current read permission and cancellation fence are checked on each call. A catalog over256 eligible spans or64KiB fails explicitly instead of returning a silently truncated list. No arbitrary search, URL or live source fetch occurs.

This additive discovery tool supplies read_evidence IDs to a bounded workflow. It does not implement the earlier planned resolve_company/list_documents issuer search and document-period metadata contracts, which remain distinct. Adding the tool updates the derived schema/registry hashes and invalidates older configured adapter hashes before proposal reservation. No AC/C criterion or original closed case schema is weakened.
