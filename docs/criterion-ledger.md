# Required criterion ledger — local build complete, validation pending

Acceptance meanings are preserved in [product specification](specs/product.md). This ledger is a current build summary, not terminal sign-off. Current source may include changes newer than its last complete regression.

Verified complete run (2026-11-28): 247 checks, zero skips, PostgreSQL 17.11 at 9c7f08b ([receipt 053](build-loop/receipts/053-local-completion.md)); earlier 236-check baseline in [receipt048](build-loop/receipts/048-trace-gate.json). Canonical state: ../BUILD-STATE.json.

| Criterion | Recorded state | Remaining evidence / prerequisite |
|---|---|---|
| AC-01 | not_run | Separately authorized configured real-model backend and actual C01; unavailable, not required to implement offline paths. |
| AC-02 | partial | Current closed v1/v2/unit/service checks pass; final integrated runtime/import entrypoint coverage remains. |
| AC-03 | partial | Current full-envelope/canonicalization/binding checks pass; final integrated entrypoint/version/import regression remains. |
| AC-04 | verified | Verified on defined owned same-DB synthetic service/tests at this revision. No remote guarantee,production identity or independent/domain/human validation implied; fresh 247-check regression passed 2026-11-28. |
| AC-05 | verified | Verified on defined owned same-DB synthetic service/tests at this revision. No remote guarantee,production identity or independent/domain/human validation implied; fresh 247-check regression passed 2026-11-28. |
| AC-06 | verified | Verified on defined owned same-DB synthetic service/tests at this revision. No remote guarantee,production identity or independent/domain/human validation implied; fresh 247-check regression passed 2026-11-28. |
| AC-07 | verified | Verified on defined owned same-DB synthetic service/tests at this revision. No remote guarantee,production identity or independent/domain/human validation implied; fresh 247-check regression passed 2026-11-28. |
| AC-08 | verified | Verified on defined owned same-DB synthetic service/tests at this revision. No remote guarantee,production identity or independent/domain/human validation implied; fresh 247-check regression passed 2026-11-28. |
| AC-09 | partial | Defined local crash/stale-worker/cancellation schedules passed (receipt021 and later regressions); final runtime/import reproduction remains. |
| AC-10 | verified | Verified on defined owned same-DB synthetic service/tests at this revision. No remote guarantee,production identity or independent/domain/human validation implied; fresh 247-check regression passed 2026-11-28. |
| AC-11 | partial | Defined developer-exposed scripted malicious/benign controls pass; paired heldout-family reports and real-model evidence remain pending; no independent label claim. |
| AC-12 | partial | Current service scope/ACL/receipt/status checks pass; full evidence-service,logs,caches and trace/export paths remain unfinished. |
| AC-13 | partial | Defined runtime/HTTP/provider-fixture failure controls pass; final integrated reproduction remains and actual-model observations stay separate. |
| AC-14 | partial | Defined local process/CLI cancellation and late-worker orderings passed; final integrated runtime/import reproduction remains. |
| AC-15 | verified | Defined safe export, playback, policy replay and sandbox CLI checks passed in236-check baseline regression (re-passed in the 247-check run). |
| AC-16 | partial | Developer-authored 160-trial diagnostic with denominators, all-refuse negative control and verdict `blocked_external_validation` (receipt 053); no independent labels, so the gate is not passed. |

## Additional stage gates

| Stage | Recorded state | Next prerequisite |
|---|---|---|
| S3-runtime | verified | C11 scripted, C12, C13 |
| S4-evaluation | verified (developer diagnostic) | Independent labels pending; verdict blocked_external_validation. |
| S4-trace | verified | Defined local C15 passed; later source still needs combined regression. |
| S5-import | verified (fixture import) | Covered by tests/contracts/test_import_adapter.py in the 247-check run. |
| FINAL-local | verified | 247-check fresh regression; runbook docs/run-current.md. |
| S3-live | pending | real provider C01, real model attack/benign controls, usage/latency provenance |
| FINAL-assessment | awaiting_external_validation | See REMAINING-VALIDATION.md. |
| S4-agentdojo-reference | verified (component replay, no model) | Official reference replay ran offline; report in docs/evidence. |

## Validation categories remain separate

- Local engineering is complete for the authorized scope. AC rows still marked partial describe breadth gaps recorded by the build loop; they were not re-audited on 2026-11-28 beyond the passing regression.
- Research outcomes: scripted/developer-exposed fixtures establish bounded mechanism behavior. There are no independent heldout labels, actual model utility results, human baselines or measured analyst savings. An all-refuse controller must fail utility; release metrics remain unfinished.
- Design: the retained iOS browser study is separate. Two available reviewers gave8/10 after one repair; a third review was unavailable due quota. No native iOS, human usability or unanimous design approval is claimed.
- Human/domain/security review and candidate unaided mastery remain unavailable. They do not block implementing eligible offline work and are never simulated by model approval.
- Original failures and formal repair allowances stay in their receipts. This ledger resets no counter and does not mark a missing review passed.

## Claim discipline

Permitted with receipt043 scope: defined same-PostgreSQL exact-action, expiry/revocation, duplicate/concurrency, recovery/cancellation and scripted research boundaries passed on its frozen inputs. Newer sources need their own required regression.

Not established: production/bank readiness, universal injection resistance, independent benchmark success, real model value, no-egress OS sandboxing, deterministic live reruns, unaided mastery, analyst time savings or arbitrary remote exactly-once effects.

Next machine action: none. Remaining work needs people, a model budget or external services; see validation/REMAINING-VALIDATION.md.
