# S3 bounded evidence discovery and combined verification

Implemented list_evidence_spans({}) through the service, research-only HTTP endpoint and runtime registry. Discovery uses the authenticated borrower/cutoff/subject, returns span metadata without body text, and fails explicitly above256 eligible rows or64KiB. It does not mislabel span digests as whole-document hashes.

**216 checks passed**, including93 actual PostgreSQL integration methods and123 component checks, zero skips, PostgreSQL17.11, confirmed owned cleanup. This run verifies the previously pending process/query/scenario work from receipts027–029 on the current code as well as discovery, ACL/cutoff/cancellation and size-limit controls.

[Exact commands, revisions, config/fixture/source hashes and logs](030-evidence-catalog.json). Research outputs and approvals remain scripted fixtures; no real model, human approval or independent/domain review is claimed. Same-UID process separation is not OS sandboxing.

S3 remains in progress. Next: scrub and verify the provider transport subprocess environment, then finish the remaining local isolation/runtime gate before evaluation/trace stages. The existing build loop remains enabled.
