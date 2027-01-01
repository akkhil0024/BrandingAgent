BEGIN;
ALTER TABLE brand_drafts DROP CONSTRAINT IF EXISTS brand_drafts_state_check;
ALTER TABLE brand_drafts ADD CONSTRAINT brand_drafts_state_check CHECK(state IN ('pending','approved','rejected'));
UPDATE brand_drafts d SET state='rejected' FROM brand_reviews r WHERE d.id=r.id AND r.decision='rejected';
CREATE TABLE IF NOT EXISTS brand_content_keys(task text, digest text, draft_id text REFERENCES brand_drafts(id), PRIMARY KEY(task,digest));
CREATE TABLE IF NOT EXISTS brand_audit(seq bigserial PRIMARY KEY, action text NOT NULL, target text NOT NULL, created_at timestamptz DEFAULT now());
COMMIT;
