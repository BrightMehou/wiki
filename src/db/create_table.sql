CREATE TABLE IF NOT EXISTS topic (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT NOW(),
    updated_at timestamptz NOT NULL DEFAULT NOW(),
    topic text NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS page (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT NOW(),
    updated_at timestamptz NOT NULL DEFAULT NOW(),
    title text NOT NULL,
    content text,
    topic_id integer REFERENCES topic(id)
);

CREATE
OR REPLACE FUNCTION set_updated_at() RETURNS trigger AS $$ BEGIN NEW.updated_at = NOW();

RETURN NEW;

END;

$$ LANGUAGE plpgsql;

CREATE
OR REPLACE TRIGGER set_updated_at_on_topic BEFORE
UPDATE
    ON topic FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE
OR REPLACE TRIGGER set_updated_at_on_page BEFORE
UPDATE
    ON page FOR EACH ROW EXECUTE FUNCTION set_updated_at();
