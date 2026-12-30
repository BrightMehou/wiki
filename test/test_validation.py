from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from src.api.user import UserCreate

USER = {"pseudo": "ada", "email": "ada@example.com", "password": "motdepasse"}
PAGE = {
    "title": "Titre",
    "user_id": 1,
    "editor_id": 2,
    "publication_date": "2026-01-01",
    "topic": "Art",
    "content": None,
}


@pytest.mark.parametrize("method, path", [("POST", "/topic/"), ("PUT", "/topic/1")])
@pytest.mark.parametrize("topic", ["", "   "])
def test_invalid_topic_is_rejected(
    client: TestClient, mock_db_conn: MagicMock, method: str, path: str, topic: str
) -> None:
    response = client.request(method, path, json={"topic": topic})

    assert response.status_code == 422
    mock_db_conn.execute.assert_not_called()


@pytest.mark.parametrize("method, path", [("POST", "/user/"), ("PUT", "/user/1")])
@pytest.mark.parametrize(
    "field, value",
    [
        ("pseudo", " "),
        ("email", ""),
        ("email", "pas-un-email"),
    ],
)
def test_invalid_user_is_rejected(
    client: TestClient,
    mock_db_conn: MagicMock,
    method: str,
    path: str,
    field: str,
    value: str,
) -> None:
    response = client.request(method, path, json=USER | {field: value})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][:2] == ["body", field]
    mock_db_conn.execute.assert_not_called()


@pytest.mark.parametrize("password", ["", "1234567"])
def test_invalid_password_is_rejected(
    client: TestClient, mock_db_conn: MagicMock, password: str
) -> None:
    response = client.post("/user/", json=USER | {"password": password})

    assert response.status_code == 422
    mock_db_conn.execute.assert_not_called()


@pytest.mark.parametrize("method, path", [("POST", "/page/"), ("PUT", "/page/1")])
@pytest.mark.parametrize("field, value", [("title", " "), ("topic", "")])
def test_invalid_page_is_rejected(
    client: TestClient,
    mock_db_conn: MagicMock,
    method: str,
    path: str,
    field: str,
    value: str,
) -> None:
    response = client.request(method, path, json=PAGE | {field: value})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", field]
    mock_db_conn.execute.assert_not_called()


def test_user_values_are_normalized() -> None:
    user = UserCreate(
        pseudo=" ada ",
        email=" ada@example.com ",
        password=" motdepasse ",
    )

    assert user.pseudo == "ada"
    assert user.email == "ada@example.com"
    assert user.password == " motdepasse "


def test_existing_invalid_data_stays_readable(
    client: TestClient, mock_db_conn: MagicMock
) -> None:
    row = {
        "id": 1,
        "pseudo": "",
        "email": "ancien",
    }
    mock_db_conn.execute.return_value.mappings.return_value.all.return_value = [row]

    response = client.get("/user/")

    assert response.status_code == 200
    assert response.json() == [row]
