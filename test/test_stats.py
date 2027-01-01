from fastapi.testclient import TestClient


def test_topic_stats(database: None, client: TestClient) -> None:
    before = client.get("/stats/topics").json()
    for topic in ("Stats A", "Stats B"):
        client.post("/topic/", json={"topic": topic})
    client.post("/page/", json={"title": "Sans thème"})
    client.post("/page/", json={"title": "Un", "topics": ["Stats A"]})
    page_id = client.post(
        "/page/", json={"title": "Deux", "topics": ["Stats A", "Art"]}
    ).json()["id"]

    stats = client.get("/stats/topics").json()

    assert stats["pages"] == before["pages"] + 3
    assert stats["pages_without_topic"] == before["pages_without_topic"] + 1
    topics = {t["topic"]: t for t in stats["topics"]}
    updated_at = client.get(f"/page/{page_id}").json()["updated_at"]
    assert topics["Stats A"]["pages"] == 2
    assert topics["Stats A"]["last_updated"] == updated_at
    assert topics["Stats B"] == {"topic": "Stats B", "pages": 0, "last_updated": None}
    counts = [t["pages"] for t in stats["topics"]]
    assert counts == sorted(counts, reverse=True)
