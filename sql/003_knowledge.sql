CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS brand_knowledge(id text PRIMARY KEY, url text NOT NULL, body text NOT NULL, hash text UNIQUE NOT NULL, embedding vector(384) NOT NULL, collected_at timestamptz DEFAULT now());
CREATE TABLE IF NOT EXISTS brand_reviews(id text PRIMARY KEY REFERENCES brand_drafts(id), hash text NOT NULL, decision text NOT NULL CHECK(decision IN ('approved','rejected')), reviewed_at timestamptz DEFAULT now());
