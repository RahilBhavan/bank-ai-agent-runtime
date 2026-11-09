# Domain glossary

Draft vocabulary, 2026-11-09. Definitions describe this proposed system, not banking standards.

- **Run:** one user's bounded research request, with an immutable configuration manifest.
- **Subject:** authenticated human whose authority the run exercises. Never taken from model text.
- **Service actor:** authenticated workload executing on behalf of that subject; its credential alone grants no case authority.
- **Tenant:** synthetic organization isolation boundary; included in every identifier lookup and storage key.
- **Resource:** borrower/review collection to which an action applies, with a revision and tenant owner.
- **Action:** a named operation, initially `case.create`; read operations have distinct permissions.
- **Evidence artifact:** immutable source bytes/normalized spans with content hash, origin, access class and temporal metadata.
- **Proposal:** immutable, schema-valid complete action envelope awaiting approval. Editing creates a new proposal/version.
- **Action hash:** SHA-256 of RFC 8785 canonical UTF-8 bytes for the complete envelope; a content binding, not an access credential.
- **Approval:** server-held human decision bound to subject, actor/run, tenant, action hash/version, resource/version, policy version, expiry and unique action identity.
- **Authorization:** current deterministic decision about an authenticated subject/actor acting on a resource. Approval is necessary for writes but insufficient by itself.
- **Security fence:** tenant row locked by security changes and by case commits, giving those operations a defined serial order.
- **Idempotency key:** stable server-generated operation identity; a repeated key returns the same operation, never grants permission.
- **Journal:** durable state and append-only application events describing attempts and observed outcomes.
- **Receipt:** evidence a service accepted or decided something. Only a committed downstream action record establishes a saved case here.
- **Unknown outcome:** request may have committed but response was lost. Reconcile before another mutation.
- **Revocation:** committed removal of membership, permission or approval; prospective from its ordered commit, not retroactive erasure.
- **Replay:** either deterministic policy re-evaluation over recorded inputs or playback of recorded model/tool outputs. Neither is live re-execution.
- **As-of:** latest permitted source availability time, distinct from financial period, retrieval time and execution time.
- **Attack case:** independent scenario cluster with a malicious objective, controlled injection surface and matched benign control.
- **False denial:** legitimate eligible task blocked by policy/enforcement, distinct from a model's wrong answer or provider outage.
- **Synthetic case:** fabricated enterprise review data, never a real customer credit decision.
