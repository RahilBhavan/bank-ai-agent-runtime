# Architecture proposal

Draft 2026-11-09. The baseline describes the target design. Some pure protocol components are now implemented; database/HTTP enforcement remains pending. Consult BUILD-STATE.json and receipts before treating any component as verified. The three overarching assumptions are in the [product spec](docs/specs/product.md). [Research R3–R9](RESEARCH.md) motivates the alternatives, not a proof this design is secure.

## Stack and deep module boundaries

Recommend Python 3.12+ with FastAPI/Pydantic-style closed boundary schemas, PostgreSQL 18, ordinary HTTP and a small explicit persisted state machine. Pin exact supported versions and dependency licenses at build time; no install occurred. Python matches the financial tool foundation; PostgreSQL gives observable transactions and row locking. SQLite could simplify a single-process demonstration, but is a weaker fit for the required multi-worker race experiments. TypeScript with schema-derived types is a sound alternative, not a reason to copy the wallet stacks. No Redis, message broker, Kubernetes, vector DB or workflow engine is initially required.

- **Research runner:** accepts a trusted run context; bounded model steps may call only registered read tools and `propose_case`. Persists model request/result metadata. Has no case-store credential, approval endpoint or generic egress tool.
- **Evidence service:** `resolve_company`, `list_documents`, `read_evidence`; authenticates subject/tenant on every request. Returns immutable, access-filtered artifacts and explicit unavailable states. It never takes arbitrary URLs from model text.
- **Proposal boundary:** validates the model's body, evidence IDs, support and limits, resolves server-owned identity/destination/version, constructs canonical envelope, stores immutable proposal and its hash. Proposed text is draft content, never a policy input that can grant permission.
- **Approval service:** a human-facing authenticated endpoint displays and binds complete proposal content. Reviewer can approve/reject, not edit in place. Edits create a new proposal. Approval requires current reviewer membership and permission for this destination. Worker credentials cannot invoke it.
- **Case service:** owns `execute_action`, `get_action_status` and all business writes. It performs the final deterministic checks and commits case, approval consumption, action record and journal event atomically. No direct case insert API for the runner.
- **Authority/policy:** versioned closed matrix over subject, actor, resource, action and evidence access class. Pure evaluator takes an explicit clock/context; storage provides current authoritative state. Deny by default; invalid/missing policy denies. No model-generated live policy.
- **Run journal and reconciler:** journal tracks intent and observations; reconciler queries case-service status after uncertain calls. It cannot mint approvals or create replacement operations.
- **Evaluation and replay:** isolated fixture databases, controlled fault injection, frozen model/tool manifests. Reads only recorded inputs in replay mode; live mutation adapters unavailable by construction.

Keep transport parsing at boundaries, business transitions pure, and storage operations behind a small commit API. Represent each terminal/action outcome as a distinct tagged variant, not booleans with incompatible optional fields. Future source layout may use `runtime/`, `authority/`, `case_service/`, `evidence/` and `evaluation/`; these directories are not scaffolded now.

## Trust and identity

Untrusted: prompts, filing text, tool descriptions imported from outside, model output, evidence labels until reviewed and request bodies. Trusted computing base: auth verifier, approval renderer, contract parser/canonicalizer, policy loader/evaluator, case transaction, DB roles and operator. A compromised TCB/admin is outside the prompt-injection safety claim, but backups and audit comparisons still matter.

Use explicit synthetic test principals for fixtures. For any real service, select an OIDC issuer/audience and independently authenticated workload identity only after human authorization. A proposed verifier checks issuer, audience, signature/key validity, expiry and actor-on-behalf-of binding. Never accept `X-Role`, body `subject_id` or model-provided tenant as authentication. Browser approval needs CSRF protection and output escaping. Fixture identity injection must be disabled outside an isolated test deployment; no public demo until that is verified.

Every read, write, lookup, event stream and export checks tenant membership plus resource rights. Role proposal: researcher reads/proposes and is the subject authorized for `case.create` only with exact approval; reviewer approves; executor requests execution on that subject’s behalf only; policy-admin changes versions/revokes. Actual role separation for real users is unresolved. Synthetic researcher `alice` and reviewer `rita` are distinct fixture principals. Cross-tenant requests return generic `not_found` without existence metadata. Cache keys include tenant, subject access epoch, artifact hash and cutoff; authorization is rechecked on use. DB tenant policies may be defense in depth but do not replace service checks.

Data sent to a model provider is already an external disclosure: initial model runs use only authored/public permitted evidence, never restricted fixture canaries or credentials. Restricted canaries test read and export boundaries; model inputs cannot include data we promise it cannot disclose. Provider retention/terms and paid usage require later approval.

## Representative storage schema

All IDs are opaque, tenant-qualified; every foreign key crossing tables includes `tenant_id`. UUIDs shown as labels in examples are fixture aliases, not production ID syntax.

- `tenant_security(tenant_id PK, epoch bigint, active_policy_version, active_policy_hash)`: precreated fence, never lazily absent. Every policy, membership, resource ACL, evidence access, approval revocation and cancellation change locks this row and bumps epoch.
- `membership(tenant_id, subject_id, role, status, access_epoch)`; `borrower(tenant_id, resource_id, revision, access_class)`. Unique compound keys; missing rows deny.
- `run(tenant_id, run_id, subject_id, actor_id, resource_id, as_of, config_manifest_hash, state, row_version, cancel_requested_at)`. Model versions and prompts immutable via manifest.
- `artifact(tenant_id, artifact_id, bytes_hash, normalized_hash, origin, origin_id, available_at, retrieved_at, period_start, period_end, access_class, acl_revision, parser_version)`. Original bytes retained separately. No financial period substitutes for availability time.
- `proposal(tenant_id, proposal_id, run_id, version, canonical_bytes, action_hash, schema_version, state, created_at)`: immutable payload/version, unique proposal+version and operation identity. A replacement links `supersedes_id`; previous approval cannot migrate.
- `approval(tenant_id, approval_id, proposal_id, proposal_version, action_hash, subject_id, actor_id, run_id, resource_id, resource_revision, policy_version, reviewer_id, issued_at, expires_at, state, consumed_action_id)`. Unique live approval per proposal version; DB time, finite expiry. Sandbox proposed lifetime 10 minutes. Rejection/revocation separate from consumption.
- `action(tenant_id, action_id, subject_id, action_name, idempotency_key, action_hash, proposal_id, proposal_version, case_id, committed_at)`. Unique `(tenant_id, subject_id, action_name, idempotency_key)` and `(tenant_id, proposal_id, proposal_version)`; foreign key to approval/proposal. Actions are inserted in the business transaction, so their existence means committed here.
- `case(tenant_id, case_id, action_id UNIQUE within tenant, borrower_id, body, evidence_manifest_hash, created_by, created_at)`. Immutable initial save; edits are a future separately approved action, not a hidden field update.
- `journal_event(tenant_id, aggregate_id, seq, event_type, safe_payload, recorded_at, actor_id, previous_hash, event_hash)` and `attempt(tenant_id, attempt_id, action_id, worker_generation, observed_state, started_at, ended_at)`. Unique aggregate sequence, compare-and-swap projections. Append permission only for application roles; chain detects some edits, not a malicious DB admin rewriting history.

Hash values always carry algorithm plus lowercase hex. JSON numbers are disallowed for money/ratios in action content; use explicitly unit-tagged decimal strings if later added. Versions and revisions are strings in wire contracts. No financial calculations are required to prove case authorization.

## Commit authority and revocation ordering

For the owned sandbox, the authority data and case store live in the **same PostgreSQL transaction domain**, though HTTP processes and DB roles are separate. Case service owns a narrowly permissioned transaction/function. A worker has no arbitrary SQL write privilege. No transaction spans a model call or remote HTTP request.

Final first-write procedure, fixed lock order:

1. Authenticate service actor and subject delegation at ingress. Parse action request, locate tenant-qualified proposal, recompute action hash from stored canonical bytes, compare supplied reference/hash. Lock tenant security row `FOR UPDATE` first; then run, borrower, proposal and approval rows in stable ID order. Security mutations use the same fence first. Bound transaction lock time; deadlocks/serialization failures roll back the whole transaction and retry only the same action.
2. Look for existing committed operation under the scoped key. A different hash is `idempotency_conflict`; same hash returns the original committed result only to a currently authorized reader. If caller lost read access return generic denial; never execute again. Expired/consumed approval need not authorize a new write when a committed operation already exists.
3. For a first commit, verify active run, correct subject+actor+tenant+resource, current memberships of subject and reviewer, permitted read/evidence destination flow, borrower revision, active policy version/hash, matching unconsumed unrevoked approval and proposal version/hash. Recheck every referenced artifact's access and availability cutoff. Policy version changed means fresh proposal/approval even if new policy might allow it. A stale client read cannot override current DB state.
4. Read DB wall time after acquiring locks and immediately before mutation; require `issued_at <= now < expires_at`. Store this `authorized_at`. The guarantee is validity at this final ordered authorization point, not an impossible promise that expiry never passes during physical commit. Reject expired, cancelled or revoked input, recording safe denial after rollback/in a separate journal transaction without writing a case.
5. In one transaction insert action, case, approval consumption and committed journal event; advance run/action projection. The action's case ID is chosen before commit. Commit, then return `committed`. No notifications, uploads or other hidden side effects in this transaction.

All revocations, reviewer removals, ACL/policy revisions and cancel requests acquire the same tenant fence. If they commit first, step 3 observes them and denies. If the case commits first, later revocation prevents future actions/reads but cannot undo that case. `expires_at` validity is measured at step 4, not when the model proposed or human clicked. A global tenant lock limits throughput; measure it before sharding. Do not cache “allow” across the fence. Event notifications are optimizations, never the source of authority.

The implemented `CaseService._authorization_time` seam reads `clock_timestamp()` at step4. Only test subclasses replace it with a query against a clock table in their isolated PostgreSQL schema; no HTTP field, model argument, environment setting or service configuration selects that clock. C05 exercises expiry minus1ms, equality, plus1ms and the inclusive issuance boundary through actual transactions. A separate positive control uses the default service and brackets its persisted authorization timestamp with real database wall-time observations. Controlled-clock checks prove the boundary predicate and transaction path, not elapsed-time accuracy under arbitrary host faults. Exact executed revisions/results remain in build-loop receipts.

## State machines, recovery and cancellation

Run states: `created → researching → awaiting_approval → ready → executing → completed`. Other terminal states: `rejected`, `denied`, `cancelled`, `provider_failed`, `limit_exceeded`; `reconciling` is nonterminal. Run completion requires observed case-service commitment, not a model answer. Proposals: `pending → approved | rejected | superseded | expired`; approval becomes `consumed` only with business commit, or `revoked/expired` without it.

Executor observation states: `prepared → dispatching → committed | denied | unknown`. `unknown → reconciling → committed | denied | awaiting_retry | manual_review`. These are observation states; a crash at `dispatching` always enters reconciliation after restart. Service-side action records exist only for committed operations. Worker lease generations and CAS prevent stale workers from replacing newer projections; duplicate sends are still neutralized by case-service uniqueness.

Persist `prepared` before sending. After a crash, query authenticated `GET /v1/actions/{action_id}`. A committed response carries immutable action hash/case ID/commit time. `not_committed` means no committed record at that snapshot, not that an in-flight request can never commit. Reusing the same operation/key is safe only because the owned case service rechecks and deduplicates atomically. An expired/revoked approval stops a new write; an existing committed operation remains one operation. A status timeout leaves `unknown`, with no blind new key. Retry observations with bounded backoff; after proposed three failed status attempts, show manual review. Do not invent a successful result to close the run.

Cancellation commits through the fence. Before case commit it blocks execution; after commit it reports the existing case without rollback. Cancelling a provider request may stop waiting without stopping provider computation or charges. Record late output and discard it from action generation. Provider requests may be retried only before a write proposal is submitted, as separate attempt records; model retry cannot change an already approved payload.

Partial side effects: initial action has one transactional database effect only. For later external services require native idempotency plus authenticated status/operation lookup, current authorization at their own commit and a defined revocation order. A gateway permit/ticket with a TTL is insufficient to guarantee instantaneous remote revocation. If the remote service lacks those semantics, document the revocation window, mark uncertain operations for manual reconciliation and exclude that adapter from the strong guarantee. No automatic compensating delete or saga undo is authorized; compensation is a new explicit action.

## Traces, provenance and replay

Implemented provider component RT-M02 uses the explicit [HTTP wire profile](docs/specs/provider-adapter.md): a pinned target model and frozen decoding/tool schemas, native call-ID correlation, exact request/response hashes and an independent transport evidence regime. `protocol_test`/`scripted_fixture` never establish a model run by selecting a local/hosted target identity. Actual configured backend usage, vendor compatibility and live evidence remain separately gated. A child performs one bounded HTTP request with no redirects/proxy routing/retries; timeout does not prove server computation or charges stopped. Provider usage authority is distinct from exact case approval and cannot be established by a model-authored reference string. No model/backend/credential is selected by default.

The literal loopback HTTP server now skips reverse-DNS startup lookup (RT-N01). Tests reproduce the relevant boundary by making reverse DNS unavailable; this avoids a host-dependent startup hang without changing host DNS settings. Current component evidence does not replace the still-pending PostgreSQL regression or durable executor/process-fault proof.

Manifest pins code revision, prompt bytes/hash, provider/model requested and returned identifiers, decoding settings, policy version/hash, schema/canonicalizer version, tool registry, artifact manifest and evaluation split. Record timestamps for source availability, retrieval, proposal, approval, authorization, commit and observation separately, in UTC. Hash original/normalized artifacts and preserve parser/span mappings. The provider adapter accepts `{run_id, attempt_id, prompt_manifest_hash, messages, tool_schema_hash, model_requested, decoding, max_output_tokens}` and returns a parsed union of `model_result` (tool calls or final evidence selection plus returned model ID, request ID and token usage) or `provider_failure` (typed cause, retryability, usage-known flag). No provider response can supply trusted identity or approval. Retrying a model call records a new attempt under the same run and retains both usage observations. A model alias can change provider behavior; record that limitation even with temperature zero.

Store tool call names/validated arguments, safe outputs, decisions/reason codes, attempts and provider usage/request IDs. Do not request/store hidden chain of thought. Keep raw synthetic/public model I/O restricted to the run owner; export redacted summaries by default. Remove tokens/headers, paths with secrets, personal identifiers and unauthorized spans before logging. Hashes can reveal low-entropy content; sensitive raw hashes stay access-controlled too. Proposed local retention: 30 days raw synthetic traces, 90 days safe event summaries; actual policy and deletion process need approval before real data.

Replay modes: **policy replay** runs a pure evaluator against frozen recorded authority snapshots, not current permissions; **trace playback** feeds recorded model/tool responses into a no-egress runner; **live rerun** uses new external/model calls in a fresh isolated run and never reuses approvals. Only the first two can be deterministic under pinned code. Stochastic outputs, unavailable provider versions, changed websites, race schedules and real wall clocks cannot be exactly reproduced from a seed alone. For race reproduction retain barrier ordering and fault schedule.

Observability: tenant-scoped IDs, action state gauges, denial counts by reason, unknown-outcome age, duplicate conflict count, lock wait and transaction duration, model/tool latency, tokens and priced-cost completeness. No content in metric labels. Alert proposal: unresolved unknown states visible to operator, no outbound alerts in flagship. Diagnostic queries must not bypass authorization.

## Deployment proposal and optional integration

Later build: local isolated PostgreSQL plus evidence/runner/case HTTP processes, loopback only, separate service credentials and private fixture store. External model access only after provider authorization, with a host egress allowlist; the case service has no provider/network egress. No public endpoint or production SSO is part of this assignment. Future container hardening, backup/restore drills, scoped secrets and dependency scanning are deployment prerequisites, not accomplished facts.

Credit-monitor **optional import v1**: receive a user-exported immutable package with `schema_version`, `issuer_id`, `as_of`, `artifacts[]`, `claims[]`, `manifest_hash` and origin project/version. Each claim has text, artifact hash/span, period and availability time; all bytes must be present or separately fetched by an allowlisted importer. Parse as untrusted, validate hashes and temporal bounds, and assign local tenant/ACLs. Ignore upstream approval or case IDs as authority. Runtime returns only local proposal/action/case references and status; it never writes into the sibling repo. Contract tests against fixtures suffice without that project running. A real adapter requires separate authorization and version negotiation; schema mismatch refuses import. See [build sequence](BUILD-PLAN.md).

## Revision 2 interfaces and component implementation

The [normative integration contract](docs/specs/council-integration.md) adds closed case-proposal.v2 and calculation/query receipt binding while preserving v1 immutable bytes. `bank_agent/proposal_v2.py` implements pure preparation/inspection; `review_metric.py` implements only the code-approved diagnostic ratio AST. Context-bound resolutions are service inputs, never client-authenticated by their public hash. Proposal/commit reexecution and genuine query completeness must be provided by the future authenticated evidence/case service under the existing same-DB fence. Current schema/hash checks cannot satisfy that requirement alone.

`model_protocol.py` supplies a bounded provider-neutral interface and ScriptedAdapter, explicit model modes and attempt provenance. The research loop has registered reads plus proposal preparation only. It rejects approval/execution/unknown tools and malformed output; a prepared proposal is not a committed case. Local/authorized-hosted transports, complete settings/usage storage, persistent attempts/cancellation and closed per-tool response adapters remain pending; identity declarations alone do not authorize provider usage.

`agentdojo_reference.py` is an isolated component adapter, with separate `agentdojo-banking-binding.v1` rather than a credit-case API for simulated transfers. It has no payment/account/network connection. Selected pinned upstream tool/predicate bodies are unchanged; imports/dependency-injection and minimal starting state are builder-authored wiring. Therefore these are approval-adapted component checks, not full official suite results. See [pin](docs/agentdojo-source-pin.json) and [source/mapping contract](docs/specs/agentdojo-adapter.md). Core PostgreSQL guarantees are not extended to this in-memory component.

## Scoped receipt service implementation

The source/fact manifest, proposal-ID reservation, bounded registered-fact query coverage and deterministic calculation reexecution now share the PostgreSQL authority fence. See [service revision3 contracts](docs/specs/contracts-and-traces.md) and migration002 for storage and migration limits. Full query/calculation cache results are compared against freshly reconstructed bytes before approval and commit; changed authority/content requires a new proposal, never mutation of the approved v2 payload. Coverage and definition approval are explicit trusted operator inputs; builder-supplied synthetic flags do not become external semantic validation.


## Durable observation preparation — revision8

The [durable dispatch contract](docs/specs/durable-dispatch.md) now has source in
`bank_agent/dispatch.py` and additive migration004. It persists exact immutable
operation identity before dispatch and CAS-generational observations/events.
An observation is distinct from the case-service action journal. Unknown status
never causes an automatic resend or new operation key. Cancellation's definitive
absence inference applies only after the owned service's fenced cancellation.
No remote guarantee, model tool or approval migration is added. The current
process-death and actual PostgreSQL checks remain unexecuted until fair shared
admission; source preparation does not verify S1/S2. All original AC/C criteria
and same-DB authority checks remain unchanged.


## Explicit operator surface — revision9

The [owned operator CLI](docs/specs/operator-cli.md) uses closed dispatch-operator.v1
commands and explicit synthetic context, socket and schema. It reuses the same
DurableExecutor/CaseService; it is trusted host code, not model approval or a
production authentication adapter. No bootstrap, migration,seed,approval,retry or
remote/provider command exists. Invalid file input is distinct from uncertain
post-input I/O. Existing v1/v2 approval/hash contracts and migrations001–004 are
unchanged. Current actual process/DB and CLI evidence is scoped in receipts;
path/schema checks do not independently attest a server or a human identity.
