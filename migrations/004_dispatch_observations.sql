-- Executor observations never authorize case writes. Case service remains final authority.
CREATE TABLE dispatch_operation (
 tenant_id text NOT NULL, proposal_id text NOT NULL, version text NOT NULL,
 subject_id text NOT NULL, actor_id text NOT NULL, run_id text NOT NULL,
 action_id text NOT NULL, action_hash text NOT NULL, idempotency_key text NOT NULL,
 generation bigint NOT NULL DEFAULT 0 CHECK (generation>=0),
 state text NOT NULL DEFAULT 'prepared' CHECK (state IN ('prepared','dispatching','unknown','committed','denied','manual_review')),
 result jsonb, reason_code text, status_failures integer NOT NULL DEFAULT 0 CHECK (status_failures BETWEEN 0 AND 3),
 PRIMARY KEY (tenant_id,proposal_id), UNIQUE (tenant_id,action_id),
 FOREIGN KEY (tenant_id,proposal_id,version) REFERENCES proposal,
 FOREIGN KEY (tenant_id,run_id) REFERENCES research_run,
 CHECK ((state='committed')=(result IS NOT NULL)),
 CHECK ((state='denied')=(reason_code IS NOT NULL))
);
CREATE TABLE dispatch_event (
 seq bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 tenant_id text NOT NULL, proposal_id text NOT NULL, generation bigint NOT NULL,
 state text NOT NULL CHECK (state IN ('prepared','dispatching','unknown','committed','denied','manual_review')),
 reason_code text, recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 FOREIGN KEY (tenant_id,proposal_id) REFERENCES dispatch_operation
);
