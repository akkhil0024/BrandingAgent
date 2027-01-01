CREATE TABLE IF NOT EXISTS brand_outcome_history(seq bigserial PRIMARY KEY,outcome_id uuid NOT NULL REFERENCES brand_outcomes(id),kind text NOT NULL,status text NOT NULL,observed_at timestamptz NOT NULL DEFAULT now());
CREATE INDEX IF NOT EXISTS brand_outcome_history_lookup ON brand_outcome_history(outcome_id,seq);
CREATE OR REPLACE FUNCTION brand_record_outcome() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP='UPDATE' THEN
   IF OLD.kind<>NEW.kind THEN RAISE EXCEPTION 'outcome kind immutable'; END IF;
   IF OLD.status=NEW.status THEN RETURN NEW; END IF;
 END IF;
 INSERT INTO brand_outcome_history(outcome_id,kind,status) VALUES(NEW.id,NEW.kind,NEW.status);
 RETURN NEW;
END $$;
DROP TRIGGER IF EXISTS brand_outcome_history_trigger ON brand_outcomes;
CREATE TRIGGER brand_outcome_history_trigger AFTER INSERT OR UPDATE ON brand_outcomes FOR EACH ROW EXECUTE FUNCTION brand_record_outcome();
INSERT INTO brand_outcome_history(outcome_id,kind,status,observed_at)
SELECT id,kind,status,now() FROM brand_outcomes o WHERE NOT EXISTS(SELECT 1 FROM brand_outcome_history h WHERE h.outcome_id=o.id);
