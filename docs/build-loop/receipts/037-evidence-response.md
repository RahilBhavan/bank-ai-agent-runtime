# S3 evidence response boundary

Added a closed HTTP evidence-response schema, requested artifact/span binding and UTF-8 body-hash verification. Invalid trust/kind/revision/timestamp fields, extra authority-looking fields and mismatched hashes/scope fail before source content reaches the adapter. Validation exception chains are suppressed to avoid echoing source values. This proves consistency, not source truth or server identity.

The focused real-loopback test reproduced acceptance before the fix and passed afterward, including a formatted-traceback canary check. Full PostgreSQL admission timed out (exit75), so zero database checks ran. Role/migration and current combined regression remain pending; expected226 methods is not a passing result.

[Exact commands and hashes](037-evidence-response.json). Next: fair gated full regression and actual failure repair before S3 exit-gate assessment. The existing loop remains enabled, with no resource-related failure-counter increment. Concurrent documentation edits remain untouched.
