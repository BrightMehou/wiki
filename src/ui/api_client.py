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
        self, topics: list[str] | None = None, user: str | None = None
    ) -> list[dict]:
        params: dict[str, Any] = {}
        if topics:
            params["topics"] = topics
        if user:
            params["user"] = user
        return self._request("GET", "/page/", params=params).json()

    # Thèmes
    def get_topics(self) -> list[dict]:
        return self._request("GET", "/topic/").json()

    def create_topic(self, topic: str) -> int:
        return self._request("POST", "/topic/", json={"topic": topic}).json()["id"]

    def update_topic(self, topic_id: int, topic: str) -> None:
        self._request("PUT", f"/topic/{topic_id}", json={"topic": topic})

    # Utilisateurs
    def get_users(self) -> list[dict]:
        return self._request("GET", "/user/").json()

    def create_user(
        self,
        *,
        first_name: str,
        last_name: str,
        pseudo: str,
        email: str,
        password: str,
    ) -> int:
        payload = {
            "first_name": first_name,
            "last_name": last_name,
            "pseudo": pseudo,
            "email": email,
            "password": password,
        }
        return self._request("POST", "/user/", json=payload).json()["id"]

    def update_user(
        self,
        user_id: int,
        *,
        first_name: str,
        last_name: str,
        pseudo: str,
        email: str,
    ) -> None:
        payload = {
            "first_name": first_name,
            "last_name": last_name,
            "pseudo": pseudo,
            "email": email,
        }
        self._request("PUT", f"/user/{user_id}", json=payload)
