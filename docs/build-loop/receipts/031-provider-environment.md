# S3 provider child environment

Reproduced a provider child inheriting synthetic host credential variables. The child now launches by absolute standalone path with isolated Python startup (-I), an empty inherited environment and explicit closed extra descriptors. Explicit endpoint/token configuration remains on stdin. No ambient fallback is added.

The regression probe failed before the fix and passed after it; the existing actual loopback HTTP worker/redirect-denial check also passed. The probe substitutes an instrumented child body while preserving launch kwargs, so its scope is explicit. No real backend was called.

The full regression exited75 after fair admission timed out; zero database checks ran. Last passing full evidence remains receipt030 on its earlier revision. Current full regression remains pending (expected217 methods, not a passing count).

[Exact commands, logs and hashes](031-provider-environment.json). Next: admit the full regression, then restricted research-service database privileges and remaining S3 exit-gate assessment. This does not establish OS sandboxing or custom TLS trust compatibility. The existing loop remains enabled and resource waiting increments no failure counter.
