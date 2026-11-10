-- Host-only safe summary storage; no grant to the research SQL role.
CREATE TABLE safe_trace (
 tenant_id text NOT NULL, trace_id text NOT NULL, run_id text NOT NULL,
 subject_id text NOT NULL, actor_id text NOT NULL, body bytea NOT NULL CHECK (octet_length(body)<=65536),
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY (tenant_id,trace_id), FOREIGN KEY (tenant_id,run_id) REFERENCES research_run
);
