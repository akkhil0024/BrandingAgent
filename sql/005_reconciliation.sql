ALTER TABLE brand_runs ADD COLUMN IF NOT EXISTS actual_micro_usd bigint CHECK(actual_micro_usd>=0);
ALTER TABLE brand_runs ADD COLUMN IF NOT EXISTS billing_reference text;
CREATE UNIQUE INDEX IF NOT EXISTS brand_billing_reference ON brand_runs(billing_reference) WHERE billing_reference IS NOT NULL;
