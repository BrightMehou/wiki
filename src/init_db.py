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
            TRUNCATE TABLE page, topic
            RESTART IDENTITY CASCADE
            """
        )
    )


def generate_pages(count: int = 200) -> list[dict]:
    """Fausses pages, modifiées à des dates étalées sur les deux dernières années."""
    pages = []
    for _ in range(count):
        points = "\n".join(f"- {fake.sentence()}" for _ in range(3))
        pages.append(
            {
                "title": fake.sentence(nb_words=4).rstrip("."),
                "topic": fake.random_element([*TOPICS, None]),
                "content": f"## {fake.sentence()}\n\n{fake.paragraph()}\n\n{points}",
                "date": fake.date_time_between("-2y", "-1d", tzinfo=UTC),
            }
        )
    return pages


def seed(connection: Connection) -> None:
    logger.info("Inserting topics and pages...")

    connection.execute(
        text("INSERT INTO topic (topic) VALUES (:topic)"),
        [{"topic": topic} for topic in TOPICS],
    )
    connection.execute(
        text(
            """
            INSERT INTO page (title, content, topic_id, created_at, updated_at)
            VALUES (
                :title,
                :content,
                (SELECT id FROM topic WHERE topic = :topic),
                :date,
                :date
            )
            """
        ),
        generate_pages(),
    )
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
