from fastapi.testclient import TestClient

from test.conftest import run_init_db


def test_views_are_counted(database: None, client: TestClient) -> None:
    page_id = client.post("/page/", json={"title": "Page vue"}).json()["id"]
    path = f"/page/{page_id}"
    created = client.get(path).json()
    assert (created["views"], created["last_viewed_at"]) == (0, None)

    for _ in range(2):
        assert client.post(f"{path}/views/").status_code == 204

    page = client.get(path).json()
    assert page["views"] == 2
    assert page["last_viewed_at"] > created["created_at"]
    # Une vue n'est pas une modification.
    assert page["updated_at"] == created["updated_at"]
    assert len(client.get(f"{path}/versions/").json()) == 1

    listed = client.get("/page/", params={"search": "Page vue"}).json()[0]
    assert listed["views"] == 2
    assert listed["last_viewed_at"] == page["last_viewed_at"]

    assert client.delete(path).status_code == 204
    assert client.post(f"{path}/views/").status_code == 404


def test_demo_views_match_versions(database: None, client: TestClient) -> None:
    run_init_db()

    for page in client.get("/page/").json():
        if page["title"] == "Bienvenue":
            continue
        versions = client.get(f"/page/{page['id']}/versions/").json()
        assert page["views"] >= len(versions)
        assert page["last_viewed_at"] >= page["updated_at"]
