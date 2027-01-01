"""Remet la base à zéro avec des données de démo, à chaque démarrage."""

import logging
from datetime import UTC
from pathlib import Path

from faker import Faker
from sqlalchemy import text
from sqlalchemy.engine import Connection

from db.connection import engine

logger = logging.getLogger(__name__)

fake = Faker("fr_FR")
Faker.seed(42)

SQL_FILE = Path(__file__).resolve().parent / "db" / "create_table.sql"

TOPICS = [
    "Art",
    "Culture",
    "Économie",
    "Éducation",
    "Environnement",
    "Géographie",
    "Histoire",
    "Informatique",
    "Langues",
    "Littérature",
    "Médecine",
    "Philosophie",
    "Politique",
    "Religion",
    "Sciences",
    "Société",
    "Sports",
    "Technologie",
    "Transports",
    "Vie quotidienne",
]

PAGE_COUNT = 30

WELCOME_TITLE = "Bienvenue"
WELCOME_CONTENT = """\
Voici votre wiki personnel. Le contenu des pages s'écrit en **Markdown** :

- une liste
- du **gras** et de l'*italique*
- un [lien](https://fr.wikipedia.org/wiki/Markdown)

Vous pouvez modifier ou supprimer cette page.
"""


def create_tables(connection: Connection) -> None:
    logger.info("Creating tables...")
    connection.exec_driver_sql(SQL_FILE.read_text(encoding="utf-8"))


def truncate_tables(connection: Connection) -> None:
    logger.info("Truncating tables...")
    connection.execute(
        text(
            """
            TRUNCATE TABLE page_view, page_version, page_topic, page, topic
            RESTART IDENTITY CASCADE
            """
        )
    )


def generate_contents(count: int) -> list[str]:
    """Versions successives d'un contenu, avec un petit changement à chaque fois."""
    heading = fake.sentence()
    paragraph = fake.paragraph()
    points = [fake.sentence() for _ in range(3)]

    contents = []
    for number in range(count):
        if number > 0:
            if fake.boolean():
                paragraph = fake.paragraph()
            else:
                points.append(fake.sentence())
        bullets = "\n".join(f"- {point}" for point in points)
        contents.append(f"## {heading}\n\n{paragraph}\n\n{bullets}")
    return contents


def generate_pages(count: int = PAGE_COUNT) -> list[dict]:
    """Fausses pages de 1 à 4 versions, étalées sur les deux dernières années."""
    pages = []
    for _ in range(count):
        contents = generate_contents(fake.random_int(1, 4))
        dates = sorted(
            fake.date_time_between("-2y", "-1d", tzinfo=UTC) for _ in contents
        )
        pages.append(
            {
                "title": fake.sentence(nb_words=4).rstrip("."),
                "topics": fake.random_elements(
                    TOPICS, length=fake.random_int(0, 3), unique=True
                ),
                "versions": [
                    {"content": content, "date": date}
                    for content, date in zip(contents, dates, strict=True)
                ],
                # Enregistrer une page l'ouvre : au moins une vue par version.
                "views": dates
                + [
                    fake.date_time_between(dates[0], "now", tzinfo=UTC)
                    for _ in range(fake.random_int(0, 20))
                ],
            }
        )
    return pages


def insert_page(connection: Connection, page: dict) -> None:
    """Crée la page puis la modifie : le trigger enregistre chaque version."""
    first, *changes = page["versions"]
    page_id = connection.execute(
        text(
            """
            INSERT INTO page (title, content, created_at, updated_at)
            VALUES (:title, :content, :date, :date)
            RETURNING id
            """
        ),
        {"title": page["title"], **first},
    ).scalar_one()
    connection.execute(
        text(
            """
            INSERT INTO page_topic (page_id, topic_id)
            SELECT :page_id, id FROM topic WHERE topic = ANY(:topics)
            """
        ),
        {"page_id": page_id, "topics": page["topics"]},
    )
    for change in changes:
        connection.execute(
            text(
                "UPDATE page SET content = :content, updated_at = :date WHERE id = :id"
            ),
            {"id": page_id, **change},
        )
    if page["views"]:
        connection.execute(
            text("INSERT INTO page_view (page_id, viewed_at) VALUES (:id, :date)"),
            [{"id": page_id, "date": date} for date in page["views"]],
        )


def seed(connection: Connection) -> None:
    logger.info("Inserting topics and pages...")

    connection.execute(
        text("INSERT INTO topic (topic) VALUES (:topic)"),
        [{"topic": topic} for topic in TOPICS],
    )

    # Ce trigger remplacerait les fausses dates de modification par la date du jour.
    trigger = "TRIGGER set_updated_at_on_page"
    connection.execute(text(f"ALTER TABLE page DISABLE {trigger}"))
    for page in generate_pages():
        insert_page(connection, page)
    connection.execute(text(f"ALTER TABLE page ENABLE {trigger}"))

    connection.execute(
        text("INSERT INTO page (title, content) VALUES (:title, :content)"),
        {"title": WELCOME_TITLE, "content": WELCOME_CONTENT},
    )


def initialize_database() -> None:
    logger.info("DB initialization started...")

    with engine.begin() as connection:
        create_tables(connection)
        truncate_tables(connection)
        seed(connection)

    logger.info("DB initialization completed successfully.")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    initialize_database()
