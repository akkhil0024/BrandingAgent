ALTER TABLE brand_publications DROP CONSTRAINT IF EXISTS brand_publications_state_check;
ALTER TABLE brand_publications ADD CONSTRAINT brand_publications_state_check CHECK(state IN ('approved','sending','published','outcome_unknown','revoked','expired'));
ALTER TABLE brand_publications DROP CONSTRAINT IF EXISTS brand_publications_account_body_hash_key;
CREATE UNIQUE INDEX IF NOT EXISTS brand_publications_active_body ON brand_publications(account,body_hash) WHERE state NOT IN ('revoked','expired');
CREATE TABLE IF NOT EXISTS brand_oauth_states(digest text PRIMARY KEY,expires_at timestamptz NOT NULL);
CREATE TABLE IF NOT EXISTS brand_oauth_tokens(account text PRIMARY KEY,ciphertext bytea NOT NULL,expires_at timestamptz NOT NULL);
