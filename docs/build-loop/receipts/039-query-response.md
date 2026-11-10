# S3 closed fact-query response

Added closed QueryFactsResponse and QueryScopeResponse validation at the HTTP boundary. Query kind, strict Boolean coverage, evidence references and receipt ID/hash reference must match their declared shapes. Extra fields and malformed values fail without source-bearing exception chains. Response structure does not prove receipt authenticity or completeness; the proposal service still validates stored receipt scope and coverage.

The actual-loopback regression failed before the fix and passed afterward, including a traceback-canary check. Full PostgreSQL admission timed out (exit75): zero database tests ran. Prior migration005/role/runtime work remains unverified; expected227 methods is not a passing count.

[Commands, source/config/fixture hashes and logs](039-query-response.json). Next: fair gated combined regression and actual failure repair before S3 gate assessment. Existing task remains enabled and resource waits increment no failure counter. Concurrent documentation edits are preserved.
