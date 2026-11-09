ALTER TABLE resource ADD COLUMN issuer_id text NOT NULL DEFAULT 'unassigned';
CREATE TABLE review_fact (
 tenant_id text NOT NULL, fact_id text NOT NULL, resource_id text NOT NULL,
 issuer_id text NOT NULL, period text NOT NULL, field text NOT NULL,
 numerator text NOT NULL, denominator text NOT NULL, unit text NOT NULL,
 artifact_id text NOT NULL, span_id text NOT NULL, source_hash text NOT NULL,
 definition_approved boolean NOT NULL DEFAULT false,
 PRIMARY KEY (tenant_id,fact_id), FOREIGN KEY (tenant_id,resource_id) REFERENCES resource,
 FOREIGN KEY (tenant_id,artifact_id,span_id) REFERENCES evidence
);
CREATE TABLE fact_coverage (
 tenant_id text NOT NULL, resource_id text NOT NULL, field text NOT NULL, period text NOT NULL,
 as_of timestamptz NOT NULL, evidence_manifest_hash text NOT NULL,
 PRIMARY KEY (tenant_id,resource_id,field,period,as_of),
 FOREIGN KEY (tenant_id,resource_id) REFERENCES resource
);
CREATE TABLE proposal_reservation (
 tenant_id text NOT NULL, run_id text NOT NULL, context_bytes bytea NOT NULL,
 PRIMARY KEY (tenant_id,run_id), FOREIGN KEY (tenant_id,run_id) REFERENCES research_run
);
CREATE TABLE review_receipt (
 tenant_id text NOT NULL, receipt_id text NOT NULL, run_id text NOT NULL, proposal_id text NOT NULL,
 context_bytes bytea NOT NULL, kind text NOT NULL CHECK (kind IN ('query','calculation')),
 request_bytes bytea NOT NULL, result_bytes bytea NOT NULL,
 PRIMARY KEY (tenant_id,proposal_id,receipt_id), FOREIGN KEY (tenant_id,run_id) REFERENCES research_run
);
