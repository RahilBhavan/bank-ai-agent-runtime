-- Reject inconsistent existing records; never repair/reassign their authority.
ALTER TABLE evidence ADD CONSTRAINT evidence_resource_scope
 UNIQUE (tenant_id,resource_id,artifact_id,span_id);
ALTER TABLE review_fact ADD CONSTRAINT review_fact_source_resource
 FOREIGN KEY (tenant_id,resource_id,artifact_id,span_id)
 REFERENCES evidence (tenant_id,resource_id,artifact_id,span_id);
