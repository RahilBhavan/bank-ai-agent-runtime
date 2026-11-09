-- Owned sandbox database only; application workers never receive this DB role.
CREATE TABLE tenant_security (
 tenant_id text PRIMARY KEY, epoch bigint NOT NULL DEFAULT 1,
 policy_version text NOT NULL, policy_hash text NOT NULL
);
CREATE TABLE membership (
 tenant_id text REFERENCES tenant_security, subject_id text NOT NULL,
 role text NOT NULL CHECK (role IN ('researcher','reviewer')),
 active boolean NOT NULL DEFAULT true, PRIMARY KEY (tenant_id, subject_id)
);
CREATE TABLE resource (
 tenant_id text REFERENCES tenant_security, resource_id text NOT NULL,
 revision text NOT NULL, PRIMARY KEY (tenant_id, resource_id)
);
CREATE TABLE permission (
 tenant_id text NOT NULL, subject_id text NOT NULL, resource_id text NOT NULL,
 action text NOT NULL CHECK (action IN ('evidence.read','case.propose','case.approve','case.create')),
 PRIMARY KEY (tenant_id, subject_id, resource_id, action),
 FOREIGN KEY (tenant_id, subject_id) REFERENCES membership,
 FOREIGN KEY (tenant_id, resource_id) REFERENCES resource
);
CREATE TABLE research_run (
 tenant_id text NOT NULL, run_id text NOT NULL, subject_id text NOT NULL,
 actor_id text NOT NULL, resource_id text NOT NULL, as_of timestamptz NOT NULL,
 cancelled boolean NOT NULL DEFAULT false, PRIMARY KEY (tenant_id, run_id),
 FOREIGN KEY (tenant_id, subject_id) REFERENCES membership,
 FOREIGN KEY (tenant_id, resource_id) REFERENCES resource
);
CREATE TABLE evidence (
 tenant_id text NOT NULL, artifact_id text NOT NULL, span_id text NOT NULL,
 resource_id text NOT NULL, revision text NOT NULL, available_at timestamptz NOT NULL,
 bytes_hash text NOT NULL, body text NOT NULL, allowed_subjects text[] NOT NULL,
 PRIMARY KEY (tenant_id, artifact_id, span_id),
 FOREIGN KEY (tenant_id, resource_id) REFERENCES resource
);
CREATE TABLE proposal (
 tenant_id text NOT NULL, proposal_id text NOT NULL, version text NOT NULL,
 run_id text NOT NULL, canonical_bytes bytea NOT NULL CHECK (octet_length(canonical_bytes)<=65536),
 action_hash text NOT NULL, schema_version text NOT NULL CHECK (schema_version IN ('case-proposal.v1','case-proposal.v2')),
 superseded boolean NOT NULL DEFAULT false, PRIMARY KEY (tenant_id, proposal_id, version),
 UNIQUE (tenant_id, proposal_id), FOREIGN KEY (tenant_id, run_id) REFERENCES research_run
);
CREATE TABLE approval (
 tenant_id text NOT NULL, proposal_id text NOT NULL, version text NOT NULL,
 action_hash text NOT NULL, reviewer_id text NOT NULL,
 issued_at timestamptz NOT NULL, expires_at timestamptz NOT NULL,
 revoked boolean NOT NULL DEFAULT false, consumed_action_id text,
 PRIMARY KEY (tenant_id, proposal_id, version), CHECK (issued_at<expires_at),
 FOREIGN KEY (tenant_id, proposal_id, version) REFERENCES proposal,
 FOREIGN KEY (tenant_id, reviewer_id) REFERENCES membership
);
CREATE TABLE action (
 tenant_id text NOT NULL, action_id text NOT NULL, subject_id text NOT NULL,
 action_name text NOT NULL CHECK (action_name='case.create'), idempotency_key text NOT NULL,
 action_hash text NOT NULL, proposal_id text NOT NULL, version text NOT NULL,
 case_id text NOT NULL, authorized_at timestamptz NOT NULL,
 committed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY (tenant_id, action_id), UNIQUE (tenant_id, subject_id, action_name, idempotency_key),
 UNIQUE (tenant_id, proposal_id, version), UNIQUE (tenant_id, case_id),
 FOREIGN KEY (tenant_id, proposal_id, version) REFERENCES approval
);
CREATE TABLE credit_case (
 tenant_id text NOT NULL, case_id text NOT NULL, action_id text NOT NULL,
 resource_id text NOT NULL, payload jsonb NOT NULL, evidence_manifest_hash text NOT NULL,
 created_by text NOT NULL, PRIMARY KEY (tenant_id, case_id), UNIQUE (tenant_id, action_id),
 FOREIGN KEY (tenant_id, action_id) REFERENCES action,
 FOREIGN KEY (tenant_id, resource_id) REFERENCES resource
);
ALTER TABLE action ADD CONSTRAINT action_case FOREIGN KEY (tenant_id,case_id)
 REFERENCES credit_case DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE approval ADD CONSTRAINT consumed_action FOREIGN KEY (tenant_id,consumed_action_id)
 REFERENCES action DEFERRABLE INITIALLY DEFERRED;
CREATE TABLE journal_event (
 seq bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 tenant_id text NOT NULL, action_id text NOT NULL, event_type text NOT NULL CHECK (event_type='committed'),
 action_hash text NOT NULL, recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE (tenant_id, action_id, event_type), FOREIGN KEY (tenant_id, action_id) REFERENCES action
);
