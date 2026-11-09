# Owned sandbox operator CLI v1

RT-OPS03 supplies a trusted local operator surface for the durable executor.
It is not a model tool, real-user authentication verifier or production DB-role
boundary. It creates no approval and performs no schema bootstrap, seed, remote
request, provider call or automatic retry. Existing service-side exact approval,
current membership/permissions, run scope and same-DB commit checks still apply.

Input is a bounded UTF-8 JSON file parsed by the shared duplicate-key/finite-value
boundary. Authoritative closed models are in `bank_agent/operator.py`:

- `schema_version` is exactly `dispatch-operator.v1`.
- `context` has only tenant_id, subject_id, actor_id and run_id, each an Identifier.
- `proposal_id` is an Identifier from an existing immutable proposal.
- `operation` is prepare, dispatch, inspect, reconcile or cancel.
- Only prepare requires/accepts action_hash, a SHA-256 Digest matching inspection.

Unknown versions, fields, commands and approval-shaped data reject. Context is
explicit synthetic operator input, not evidence that a real person authenticated.
The host operator already belongs to the trusted computing base; model output
cannot select this process, context, connection or a reviewer credential.

The command requires `--sandbox`, an explicit socket directory exactly within
`~/scratch/bank-ai-agent-runtime/build-loop/pg-<8 hex>/s` without symlink resolution
changes, and a test_ or sandbox_ schema followed by 32 hex characters. It rejects
all ambient PG-prefixed environment keys. The connection fixes postgres database,
postgres fixture user and port 5432. An explicit nonsecret synthetic fixture
password replaces the failed /dev/null passfile approach; the isolated trust-auth
fixture does not require a real password. No user's credential file or configured
backend is selected. Path/schema restrictions reduce accidental targeting; the
CLI does not independently attest a Docker ownership label or server provenance.
The owned harness remains responsible for provisioning and nonce-label checks.

For an already prepared, approved proposal, each operator command is a fresh
process. Prepare persists the original action/key/hash, dispatch invokes current
authority, inspect reads the local projection, reconcile looks up commitment
without resending, and cancel uses the owned service's security fence. Unknown
or manual-review work stays visible. Operator retry/resend and production identity
integration remain separately unimplemented; this interface cannot make unknown
work appear completed by allocating another operation.

Output is canonical JSON containing only state, safe code and action/proposal/
case metadata, not proposal content, input paths, credentials or raw exception
text. Exit 0 means the command completed (for example prepared or committed),
exit 2 invalid input/config, exit 3 unknown/manual/pending execution, and exit 4
denial. Missing/partial output or an unexpected process failure requires status
reconciliation; it is not evidence of noncommitment. File-read errors reject
before service construction. I/O failure after request parsing is unknown.

`tests/unit/test_operator_boundary.py` covers strict commands, connection limits,
credential-canary redaction and uncertain I/O classification. The I/O failure test
injects an exception at the executor boundary; it is not an actual lost DB reply.
`tests/integration/test_operator_cli.py` uses fresh processes and actual owned
PostgreSQL for approved commit/reconciliation, unapproved denial, unknown without
resend and cancellation before/after commit. Test definitions are not executed
results. Exact revisions, initial libpq warning failures, repairs and admission/
execution outcomes are in build-loop receipts. All principals, passwords, canaries
and labels are builder-authored fixtures; no independent/domain/human/model proof.

First-party [libpq environment documentation](https://www.postgresql.org/docs/17/libpq-envars.html)
identifies connection defaults including hostaddr and service selection. Its
[password-file documentation](https://www.postgresql.org/docs/17/libpq-pgpass.html)
explains password-file fallback when a password was not otherwise supplied.
The explicit fixture connection is an implementation choice, not a production
credential recommendation. Original page bytes/hashes were not archived.


Receipt019 records182 passing checks on source `f22be5a`,actual PostgreSQL17.11,
zero skips and confirmed owned cleanup. The initial182-check run on `03a0c44`
passed177 and failed the five CLI methods at their first prepare command due
to stderr warnings; later statements in those failed methods were not executed.
The complete repaired run exercised those remaining CLI assertions. This closes
RT-OPS03's bounded operator implementation checks; broader runtime/fault matrices
and all external validation claims remain separate.

Connection-source limits: the environment/password-file behavior above is based
on first-party libpq documentation and observed configuration/error controls.
No syscall audit of credential-file access was performed. The receipt records
client libpq separately from PostgreSQL server version; matching documentation
and an empty stderr are not universal secret-isolation evidence.
