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
    content text
);

CREATE TABLE IF NOT EXISTS page_topic (
    page_id integer NOT NULL REFERENCES page(id) ON DELETE CASCADE,
    topic_id integer NOT NULL REFERENCES topic(id),
    PRIMARY KEY (page_id, topic_id)
);

CREATE INDEX IF NOT EXISTS page_topic_topic_id_idx ON page_topic (topic_id);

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
