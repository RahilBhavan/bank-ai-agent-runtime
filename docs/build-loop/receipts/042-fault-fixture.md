# S3 completed run reconciled and fault fixture repaired

The old command ran after its wrapper disappeared:227 methods executed,226 passed and1 errored, zero skips. This is a failed full regression. Its input manifest still matched; cleanup recovery confirmed the exact owned container and mount absent.

The failing malformed-response test used an empty read request, so request validation prevented the intended transport exercise. Repaired it to send valid artifact/span IDs while preserving malformed-response rejection and single-request assertions. The focused method now passes.

[Commands, logs, source hashes and limits](042-fault-fixture.json). One check-042 full regression is pending through the shared gate; no passing result is claimed. Reconcile its native completion before replacement or further changes. External/model/independent gates and AC/C criteria remain unchanged.
