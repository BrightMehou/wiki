from typing import Any

import httpx2


class WikiClient:
    """Client HTTP de l'API Wiki, sans dépendance à Streamlit."""

    def __init__(
        self,
        base_url: str,
        timeout: float = 30,
        transport: httpx2.BaseTransport | None = None,
    ) -> None:
        self._http = httpx2.Client(
            base_url=base_url, timeout=timeout, transport=transport
        )

    def _request(self, method: str, path: str, **kwargs: Any) -> httpx2.Response:
        response = self._http.request(method, path, **kwargs)
        response.raise_for_status()
        return response

    # Pages
    def get_pages(
        self,
        topics: list[str] | None = None,
        search: str | None = None,
    ) -> list[dict]:
        params: dict[str, Any] = {}
        if topics:
            params["topics"] = topics
        if search:
            params["search"] = search
        return self._request("GET", "/page/", params=params).json()

    def get_page(self, page_id: int) -> dict:
        return self._request("GET", f"/page/{page_id}").json()

    def get_page_image(self, page_id: int) -> bytes:
        return self._request("GET", f"/page/{page_id}/image").content

    def create_page(self, page: dict[str, Any]) -> int:
        return self._request("POST", "/page/", json=page).json()["id"]

    def update_page(self, page_id: int, page: dict[str, Any]) -> None:
        self._request("PUT", f"/page/{page_id}", json=page)

    def delete_page(self, page_id: int) -> None:
        self._request("DELETE", f"/page/{page_id}")

    def create_page_view(self, page_id: int) -> None:
        self._request("POST", f"/page/{page_id}/views/")

    # Versions des pages
    def get_page_versions(self, page_id: int) -> list[dict]:
        return self._request("GET", f"/page/{page_id}/versions/").json()

    def get_page_version(self, page_id: int, version: int) -> dict:
        return self._request("GET", f"/page/{page_id}/versions/{version}").json()

    def restore_page_version(self, page_id: int, version: int) -> None:
        self._request("POST", f"/page/{page_id}/versions/{version}/restore")

    # Thèmes
    def get_topics(self) -> list[dict]:
        return self._request("GET", "/topic/").json()

    def create_topic(self, topic: str) -> int:
        return self._request("POST", "/topic/", json={"topic": topic}).json()["id"]

    def update_topic(self, topic_id: int, topic: str) -> None:
        self._request("PUT", f"/topic/{topic_id}", json={"topic": topic})

    # Statistiques
    def get_topic_stats(self) -> dict:
        return self._request("GET", "/stats/topics").json()

    def get_activity_stats(self) -> dict:
        return self._request("GET", "/stats/activity").json()
