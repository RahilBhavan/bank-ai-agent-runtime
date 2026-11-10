-- Inert columns allow row-lock privileges without identity/version mutation.
-- Never used as policy, context, approval or evidence inputs.
ALTER TABLE resource ADD COLUMN lock_marker boolean NOT NULL DEFAULT false;
ALTER TABLE research_run ADD COLUMN lock_marker boolean NOT NULL DEFAULT false;

-- Preparation may revoke old reservations, never restore approval authority.
CREATE FUNCTION prevent_approval_reactivation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF OLD.revoked AND NOT NEW.revoked THEN
  RAISE EXCEPTION 'approval_reactivation_denied' USING ERRCODE='42501';
 END IF;
 RETURN NEW;
END;
$$;
CREATE TRIGGER approval_revocation_monotonic BEFORE UPDATE ON approval
 FOR EACH ROW EXECUTE FUNCTION prevent_approval_reactivation();
