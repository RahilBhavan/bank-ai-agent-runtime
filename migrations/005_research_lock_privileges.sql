-- Inert columns allow row-lock privileges without identity/version mutation.
-- Never used as policy, context, approval or evidence inputs.
ALTER TABLE resource ADD COLUMN lock_marker boolean NOT NULL DEFAULT false;
ALTER TABLE research_run ADD COLUMN lock_marker boolean NOT NULL DEFAULT false;
