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
    assert topics["Stats B"] == {
        "topic": "Stats B",
        "pages": 0,
        "last_updated": None,
        "views": 0,
        "changes": 0,
    }
    counts = [t["pages"] for t in stats["topics"]]
    assert counts == sorted(counts, reverse=True)


def test_activity_stats(database: None, client: TestClient) -> None:
    client.post("/topic/", json={"topic": "Stats C"})
    before = client.get("/stats/activity").json()

    page = {"title": "Populaire", "topics": ["Stats C"], "content": "0"}
    page_id = client.post("/page/", json=page).json()["id"]
    path = f"/page/{page_id}"
    created = client.get("/stats/activity").json()
    assert created["pages_never_viewed"] == before["pages_never_viewed"] + 1
    # La création n'est pas une modification.
    assert created["recent_changes"] == before["recent_changes"]

    # Plus que les pages de démo : 24 vues et 3 modifications au maximum.
    for _ in range(30):
        client.post(f"{path}/views/")
    for number in range(1, 6):
        client.put(path, json=page | {"content": str(number)})

    stats = client.get("/stats/activity").json()
    assert stats["views"] == before["views"] + 30
    assert stats["recent_views"] == before["recent_views"] + 30
    assert stats["recent_changes"] == before["recent_changes"] + 5
    assert stats["pages_never_viewed"] == before["pages_never_viewed"]

    assert len(stats["months"]) == 12
    assert stats["months"][:-1] == before["months"][:-1]
    assert stats["months"][-1]["views"] == before["months"][-1]["views"] + 30
    assert stats["months"][-1]["changes"] == before["months"][-1]["changes"] + 5

    top = {"id": page_id, "title": "Populaire", "views": 30, "changes": 5}
    assert stats["most_viewed"][0] == stats["most_changed"][0] == top
    assert len(stats["most_viewed"]) == 10

    topics = {t["topic"]: t for t in client.get("/stats/topics").json()["topics"]}
    assert (topics["Stats C"]["views"], topics["Stats C"]["changes"]) == (30, 5)
