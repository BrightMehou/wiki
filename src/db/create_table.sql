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

-- Toutes les versions du contenu des pages, y compris l'actuelle.
CREATE TABLE IF NOT EXISTS page_version (
    page_id integer NOT NULL REFERENCES page(id) ON DELETE CASCADE,
    version integer NOT NULL,
    created_at timestamptz NOT NULL,
    content text,
    PRIMARY KEY (page_id, version)
);

-- Une ligne à chaque ouverture d'une page dans l'interface.
CREATE TABLE IF NOT EXISTS page_view (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    page_id integer NOT NULL REFERENCES page(id) ON DELETE CASCADE,
    viewed_at timestamptz NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS page_view_page_id_idx ON page_view (page_id, viewed_at);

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

-- Ajoute une version quand le contenu change.
CREATE
OR REPLACE FUNCTION save_page_version() RETURNS trigger AS $$ BEGIN
    IF TG_OP = 'UPDATE'
        AND NEW.content IS NOT DISTINCT FROM OLD.content THEN
        RETURN NULL;
    END IF;

    INSERT INTO page_version (page_id, version, created_at, content)
    SELECT NEW.id, COALESCE(MAX(version), 0) + 1, NEW.updated_at, NEW.content
    FROM page_version
    WHERE page_id = NEW.id;

    RETURN NULL;
END;

$$ LANGUAGE plpgsql;

CREATE
OR REPLACE TRIGGER save_version_on_page
AFTER
INSERT
    OR
UPDATE
    ON page FOR EACH ROW EXECUTE FUNCTION save_page_version();
