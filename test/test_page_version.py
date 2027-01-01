import pytest
from fastapi.testclient import TestClient

from test.conftest import run_init_db


@pytest.fixture
def path(database: None, client: TestClient) -> str:
    """Page qui a deux versions."""
    page = {"title": "Un", "topics": ["Art"], "content": "a"}
    path = f"/page/{client.post('/page/', json=page).json()['id']}"
    client.put(path, json={"title": "Deux", "topics": ["Sciences"], "content": None})
    return path


def numbers(client: TestClient, path: str) -> list[int]:
    return [v["version"] for v in client.get(f"{path}/versions/").json()]


def test_each_change_creates_a_version(client: TestClient, path: str) -> None:
    versions = client.get(f"{path}/versions/").json()

    assert [v["version"] for v in versions] == [2, 1]
    assert versions[0]["created_at"] == client.get(path).json()["updated_at"]
    assert client.get(f"{path}/versions/1").json()["content"] == "a"
    assert client.get(f"{path}/versions/2").json()["content"] is None


def test_same_content_creates_no_version(client: TestClient, path: str) -> None:
    update = {"title": "Trois", "topics": ["Art"], "content": None}
    assert client.put(path, json=update).status_code == 204

    page = client.get(path).json()
    assert (page["title"], page["topics"]) == ("Trois", ["Art"])
    assert numbers(client, path) == [2, 1]


def test_restore_adds_a_version(client: TestClient, path: str) -> None:
    assert client.post(f"{path}/versions/1/restore").status_code == 204

    page = client.get(path).json()
    assert (page["title"], page["content"]) == ("Deux", "a")
    assert page["topics"] == ["Sciences"]
    assert numbers(client, path) == [3, 2, 1]
    assert client.get(f"{path}/versions/2").json()["content"] is None


def test_unknown_version(client: TestClient, path: str) -> None:
    assert client.get(f"{path}/versions/9").status_code == 404
    assert client.post(f"{path}/versions/9/restore").status_code == 404
    assert numbers(client, path) == [2, 1]


def test_versions_are_deleted_with_the_page(client: TestClient, path: str) -> None:
    assert client.delete(path).status_code == 204

    assert client.get(f"{path}/versions/").status_code == 404
    assert client.get(f"{path}/versions/1").status_code == 404


def test_demo_pages_have_versions(database: None, client: TestClient) -> None:
    run_init_db()

    counts = set()
    for page in client.get("/page/").json():
        path = f"/page/{page['id']}"
        versions = client.get(f"{path}/versions/").json()
        dates = [v["created_at"] for v in versions]
        detail = client.get(path).json()

        assert dates == sorted(dates, reverse=True)
        assert (dates[0], dates[-1]) == (detail["updated_at"], detail["created_at"])
        counts.add(len(versions))
    assert counts == {1, 2, 3, 4}
