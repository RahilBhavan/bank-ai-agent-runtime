# Passive import component

Code `480c30a4327bf2f50e2c235834f85ca89db3722d` implements closed credit-evidence.import.v1 -> local evidence scope -> actual pure case-proposal.v2 preparation. Local IDs/ACL metadata are assigned; inline bytes/hashes, UTF-8 spans, issuer/period/cutoff and allowed source hashes are checked. Unknown upstream authority fields reject. Source/ACL changes invalidate the old v2 binding. No network/sibling dependency, approval or case write.

Eleven targeted tests pass. Valid CLI produced action hash `sha256:58a2d98f6f91af677f22ea15386ef308bc9119609d2873f911d9917cc02ec379`; denied source returned exit 2/source_denied. [Exact commands/results/source-fixture-config hashes](009-passive-import.json). Generated schema matches its model; 23 local links resolve and whitespace check passed.

Full regression and PostgreSQL smoke were not admitted (exit 75), so no database/model/service AC is marked passing. Last host sample 2,862.03 MiB versus 4,096 MiB floor. All fixtures/oracles were builder authored and exposed; no domain or independent review.

S5 remains incomplete until authenticated durable storage, fresh local identities, human approval and current-authority commit integration exist. The independent S5-import-contract preparation branch does not bypass S4/S1 dependencies. Next shared gate: combined 68 authored tests then actual PostgreSQL smoke; next service work: S1 current-authority v1/v2 case transaction and original race/recovery checks. Existing schedule remains enabled in waiting_for_capacity; no new loop/model/external authority.
