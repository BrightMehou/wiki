from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.dialects import postgresql

PAGE = {
    "title": "Titre",
    "user_id": 1,
    "editor_id": 2,
    "publication_date": "2026-01-01",
    "topic": "Art",
    "content": "# Bonjour",
}


def last_sql(mock_db_conn: MagicMock) -> str:
    """Dernière requête exécutée, valeurs incluses, sur une seule ligne."""
    statement = mock_db_conn.execute.call_args.args[0]
    compiled = statement.compile(
        dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True}
    )
    return " ".join(str(compiled).split())


def test_create_page_without_date_and_topic(
    client: TestClient, mock_db_conn: MagicMock
) -> None:
    mock_db_conn.execute.return_value.scalar.return_value = 5

    response = client.post("/page/", json={"title": "Titre", "user_id": 1})

    assert response.status_code == 201
    assert response.json() == {"id": 5}
    assert "VALUES ( 1, 'Titre', NULL, NULL, NULL )" in last_sql(mock_db_conn)


def test_update_page_accepts_explicit_null(
    client: TestClient, mock_db_conn: MagicMock
) -> None:
    mock_db_conn.execute.return_value.rowcount = 1

    response = client.put(
        "/page/3",
        json=PAGE | {"publication_date": None, "topic": None, "content": None},
    )

    assert response.status_code == 204
    sql = last_sql(mock_db_conn)
    assert "SET editor_id = 2," in sql
    assert "user_id" not in sql
    assert (
        "publication_date = NULL, topic_id = NULL, content = NULL WHERE id = 3" in sql
    )


@pytest.mark.parametrize("field", ["publication_date", "topic", "content", "editor_id"])
def test_update_page_rejects_missing_field(
    client: TestClient, mock_db_conn: MagicMock, field: str
) -> None:
    payload = {key: value for key, value in PAGE.items() if key != field}

    response = client.put("/page/3", json=payload)

    assert response.status_code == 422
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


def test_get_pages_returns_null_date_and_topic(
    client: TestClient, mock_db_conn: MagicMock
) -> None:
    row = {
        "id": 1,
        "title": "Titre",
        "pseudo": "ada",
        "publication_date": None,
        "topic": None,
    }
    mock_db_conn.execute.return_value.mappings.return_value.all.return_value = [row]

    response = client.get("/page/")

    assert response.status_code == 200
    assert response.json() == [row]
    assert "LEFT JOIN topic" in str(mock_db_conn.execute.call_args.args[0])


def test_content_whitespace_is_kept(
    client: TestClient, mock_db_conn: MagicMock
) -> None:
    mock_db_conn.execute.return_value.scalar.return_value = 5

    client.post("/page/", json=PAGE | {"topic": None, "content": "    code\n"})

    params = mock_db_conn.execute.call_args.args[0].compile().params
    assert "    code\n" in params.values()


def test_search_filters_title_and_content(
    client: TestClient, mock_db_conn: MagicMock
) -> None:
    mock_db_conn.execute.return_value.mappings.return_value.all.return_value = []

    response = client.get("/page/", params={"search": "chat"})

    assert response.status_code == 200
    sql = last_sql(mock_db_conn)
    assert "p.title ILIKE" in sql
    assert "p.content ILIKE" in sql


def test_get_page(client: TestClient, mock_db_conn: MagicMock) -> None:
    row = {
        "id": 3,
        "title": "Titre",
        "pseudo": "ada",
        "publication_date": "2026-01-01",
        "topic": "Art",
        "content": "# Bonjour",
        "editor": "bob",
        "updated_at": "2026-02-03T10:00:00Z",
    }
    mock_db_conn.execute.return_value.mappings.return_value.first.return_value = row

    response = client.get("/page/3")

    assert response.status_code == 200
    assert response.json() == row


def test_get_missing_page(client: TestClient, mock_db_conn: MagicMock) -> None:
    mock_db_conn.execute.return_value.mappings.return_value.first.return_value = None

    assert client.get("/page/3").status_code == 404


@pytest.mark.parametrize("rowcount, expected", [(1, 204), (0, 404)])
def test_delete_page(
    client: TestClient, mock_db_conn: MagicMock, rowcount: int, expected: int
) -> None:
    mock_db_conn.execute.return_value.rowcount = rowcount

    assert client.delete("/page/3").status_code == expected
    assert mock_db_conn.commit.called == (rowcount == 1)


@pytest.mark.parametrize(
    "method, path, role", [("POST", "/page/", "author"), ("PUT", "/page/1", "editor")]
)
def test_unknown_user_is_rejected(
    client: TestClient, mock_db_conn: MagicMock, method: str, path: str, role: str
) -> None:
    mock_db_conn.execute.return_value.fetchone.return_value = None

    response = client.request(method, path, json=PAGE | {"topic": None})

    assert response.status_code == 422
    assert f"Invalid {role}" in response.json()["detail"]
    mock_db_conn.commit.assert_not_called()
