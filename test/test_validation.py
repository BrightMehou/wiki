from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

PAGE = {"title": "Titre", "topic": "Art", "content": None}


@pytest.mark.parametrize("method, path", [("POST", "/topic/"), ("PUT", "/topic/1")])
@pytest.mark.parametrize("topic", ["", "   "])
def test_invalid_topic_is_rejected(
    client: TestClient, mock_db_conn: MagicMock, method: str, path: str, topic: str
) -> None:
    response = client.request(method, path, json={"topic": topic})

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
