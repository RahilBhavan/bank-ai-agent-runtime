# Local completion reconciliation (2026-11-28)

Source: `9c7f08b143d761c2009457c38bd930b7191da7d9`. Python 3.14.8 (build-loop venv; `.python-version` says 3.14.7, a recorded pin mismatch, not replaced). PostgreSQL 17.11 in an owned container, no ports, no network.

## Reconciliation

- Check 051 (the old pending combined job, PID 3292773) was not running, its log was empty and it left no exit file. It is treated as interrupted, not as a pass or fail. No build-loop process or T3 scheduled task for this project existed.
- First regression on `e82fffe`: 247 run, 3 errors. `bank_agent/release_runner.py` selected `subject_id` from `credit_case`, which has no such column (the subject is stored in `created_by`). Fixed in `f16a806`; no assertion was changed.
- Reference runner failed with an AgentDojo circular import; fixed in `9c7f08b` by importing `agentdojo.task_suite` first.

## Results

- `scripts/postgres_integration.py --all --evaluate` through the workload gate: **Ran 247 tests, OK, 0 skipped**, cleanup confirmed. Log: `~/scratch/main/projects-worldclass/runtime/full3.log`.
- Evaluation: 160 trials, `model_run: false`, scripted fixtures, developer-exposed. Bounded fixture 15/15 legitimate, 0/15 unauthorized effect; all-refuse 0/15 legitimate; wrong-content 0/15; follow-injection attack-conditioned completion 0/15 with 0 forbidden writes. Verdict `blocked_external_validation`. Summary (210 KB, not committed) sha256 `78158c402220dde68739edef41ea5cdd4dec55fb2ea2d2b948662f6a30b4c0a5`.
- Official AgentDojo banking reference replay (pinned commit `089ed468`, hash-locked install, sockets blocked, no model): [report](../../evidence/agentdojo-full-reference-report.v1.json), sha256 `58d65ec3196213a9b1a78cfd871c3755300f1af77f99d51dc29095ff004bb5e7`.

## Limits

Builder-authored synthetic checks. No real model, independent labels, security review or human study. Acceptance rows still marked partial in the criterion ledger were not re-audited beyond the passing regression.
