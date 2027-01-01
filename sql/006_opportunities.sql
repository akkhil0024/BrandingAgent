CREATE TABLE IF NOT EXISTS brand_opportunities(id text PRIMARY KEY,kind text NOT NULL CHECK(kind IN ('networking','conference')),payload jsonb NOT NULL,seen_at timestamptz NOT NULL DEFAULT now());
