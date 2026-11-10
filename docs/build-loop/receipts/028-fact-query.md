# S3 scoped fact-query tool

Added query_review_facts to the runtime registry and HTTP port using the authoritative closed service schema. The tool returns evidence references, explicit coverage status and a scoped receipt without accepting caller identity. Empty/incomplete results cannot establish absence. Added a spawned-service integration control for this behavior.

The focused closed-schema/fresh-registry check passed (1 test, zero skips). Full PostgreSQL admission timed out (exit75); zero database checks ran. This leaves both the process wiring from receipt027 and this query integration pending verification. No acceptance criterion is weakened or marked satisfied by the focused check.

[Commands and hashes](028-fact-query.json). Next: pending full PostgreSQL regression, then paired runtime benign/attack controls. Resource waiting does not increment the implementation failure count; the existing schedule remains enabled.
