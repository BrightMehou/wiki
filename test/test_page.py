from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from test.conftest import run_init_db

PAGE = {"title": "Les chats", "topic": "Art", "content": "    code\n# Bonjour"}


def test_page_crud(database: None, client: TestClient) -> None:
    """Teste le cycle complet de vie d'une page."""
    response = client.post("/page/", json=PAGE)
    assert response.status_code == 201
    path = f"/page/{response.json()['id']}"

    created = client.get(path).json()
    assert {key: created[key] for key in PAGE} == PAGE

    update = {"title": "Les chiens", "topic": None, "content": None}
    assert client.put(path, json=update).status_code == 204

    updated = client.get(path).json()
    assert {key: updated[key] for key in update} == update
    assert updated["updated_at"] > created["updated_at"]

    assert client.delete(path).status_code == 204
    for method in ("GET", "DELETE"):
        assert client.request(method, path).status_code == 404
    assert client.put(path, json=update).status_code == 404


def test_list_filters_and_order(database: None, client: TestClient) -> None:
    def add(**page: str) -> int:
        return client.post("/page/", json=page).json()["id"]

    def ids(**params: str | list[str]) -> list[int]:
        return [page["id"] for page in client.get("/page/", params=params).json()]

    # Thèmes propres au test : les fausses pages utilisent déjà les autres.
    for topic in ("Thème A", "Thème B"):
        client.post("/topic/", json={"topic": topic})

    first = add(title="Zèbre", topic="Thème A")
    second = add(title="Savane", content="On y voit un zèbre")
    third = add(title="Autre", topic="Thème B")

    assert ids(search="ZÈBRE") == [second, first]
    assert ids(topics=["Thème A", "Thème B"]) == [third, first]
    assert ids(topics=["Thème A"], search="zèbre") == [first]
    assert ids(search="introuvable") == []
    assert ids()[:3] == [third, second, first]


def test_restart_resets_data(database: None, client: TestClient) -> None:
    client.post("/page/", json=PAGE | {"title": "À effacer"})

    run_init_db()

    pages = client.get("/page/").json()
    assert len(pages) == 201
    assert pages[0]["title"] == "Bienvenue"
    assert "À effacer" not in [page["title"] for page in pages]


@pytest.mark.parametrize("field", ["topic", "content"])
def test_update_page_rejects_missing_field(
    client: TestClient, mock_db_conn: MagicMock, field: str
) -> None:
    payload = {key: value for key, value in PAGE.items() if key != field}

    assert client.put("/page/3", json=payload).status_code == 422
    mock_db_conn.execute.assert_not_called()


@pytest.mark.parametrize("method, path", [("POST", "/page/"), ("PUT", "/page/1")])
def test_unknown_topic_is_rejected(
    client: TestClient, mock_db_conn: MagicMock, method: str, path: str
) -> None:
    mock_db_conn.execute.return_value.fetchone.return_value = None

    response = client.request(method, path, json=PAGE)

    assert response.status_code == 422
    assert "Invalid topic" in response.json()["detail"]
    mock_db_conn.commit.assert_not_called()
