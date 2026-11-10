# S3 HTTP fault boundary

Fixed a reproduced framing bug: valid JSON in a response shorter than its declared Content-Length was accepted. The port now rejects an incomplete declared body. Red and green focused logs, revisions and hashes are recorded in [the receipt](026-http-faults.json).

The admitted full runner reports **205 tests OK**, zero skips, actual PostgreSQL 17.11 and confirmed owned cleanup. Its original shell exit result was lost during compaction; the retained runner result is explicit, without an invented exit code. Five fault controls cover truncation, redirects, oversized/ambiguous JSON, trickled body deadline and safe denial redaction.

S3 remains in progress. Next: separate-process service wiring, then paired attack/benign runtime scenarios. No actual model, native iOS, independent security or domain validation is claimed.
