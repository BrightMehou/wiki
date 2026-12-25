import json

import httpx2
import pytest

from src.ui.api_client import WikiClient


def make_client(
    response: httpx2.Response,
) -> tuple[WikiClient, list[httpx2.Request]]:
    """Client branché sur un faux transport qui enregistre les requêtes."""
    requests: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return response

    client = WikiClient("http://api", transport=httpx2.MockTransport(handler))
    return client, requests


def test_get_pages_sends_filters() -> None:
    client, requests = make_client(httpx2.Response(200, json=[{"id": 1}]))

    assert client.get_pages(topics=["Art", "Histoire"], user="bob") == [{"id": 1}]
    assert requests[0].url.path == "/page/"
    assert requests[0].url.params.get_list("topics") == ["Art", "Histoire"]
    assert requests[0].url.params["user"] == "bob"


def test_get_pages_omits_empty_filters() -> None:
    client, requests = make_client(httpx2.Response(200, json=[]))

    client.get_pages(topics=[], user="")

    assert not requests[0].url.params


def test_create_user_sends_password_and_returns_id() -> None:
    client, requests = make_client(httpx2.Response(201, json={"id": 7}))
    user = {
        "first_name": "Ada",
        "last_name": "Lovelace",
        "pseudo": "ada",
        "email": "ada@example.com",
        "password": "secret",
    }

    assert client.create_user(**user) == 7
    assert requests[0].method == "POST"
    assert json.loads(requests[0].content) == user


def test_update_topic_accepts_empty_response() -> None:
    client, requests = make_client(httpx2.Response(204))

    client.update_topic(3, "Python")

    assert requests[0].method == "PUT"
    assert requests[0].url.path == "/topic/3"
    assert json.loads(requests[0].content) == {"topic": "Python"}


def test_http_error_is_raised() -> None:
    client, _ = make_client(httpx2.Response(404, json={"detail": "absent"}))

    with pytest.raises(httpx2.HTTPStatusError):
        client.update_topic(99, "Python")
