import os
import subprocess
import sys
from collections.abc import Generator
from unittest.mock import MagicMock

# Base réservée aux tests : ne jamais toucher aux vraies pages du wiki.
# À définir avant d'importer l'application.
TEST_DB_NAME = f"wiki_test_{os.getpid()}"
os.environ["DB_NAME"] = TEST_DB_NAME

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from pytest_mock import MockerFixture  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402

from src.api.main import app  # noqa: E402
from src.db.connection import DB_URL, engine, get_db  # noqa: E402


def run_init_db() -> None:
    """Lance le script comme le fait docker-compose."""
    subprocess.run([sys.executable, "src/init_db.py"], check=True)


@pytest.fixture
def client() -> Generator[TestClient]:
    """Fixture fournissant un client de test pour FastAPI."""
    with TestClient(app) as c:
        yield c


@pytest.fixture
def mock_db_conn(mocker: MockerFixture) -> Generator[MagicMock]:
    """Surcharge la dépendance de la base de données avec un mock."""
    mock_conn = mocker.MagicMock()

    app.dependency_overrides[get_db] = lambda: mock_conn

    yield mock_conn

    app.dependency_overrides.clear()


@pytest.fixture(scope="session")
def database() -> Generator[None]:
    """Crée une base temporaire, supprimée à la fin des tests."""
    server = create_engine(
        DB_URL.set(database="postgres"), isolation_level="AUTOCOMMIT"
    )
    with server.connect() as connection:
        connection.execute(text(f"CREATE DATABASE {TEST_DB_NAME}"))
        try:
            run_init_db()
            yield
        finally:
            engine.dispose()
            connection.execute(text(f"DROP DATABASE {TEST_DB_NAME} WITH (FORCE)"))
    server.dispose()
