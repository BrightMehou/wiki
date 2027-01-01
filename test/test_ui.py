from io import BytesIO
from pathlib import Path
from unittest.mock import MagicMock

import httpx2
import pytest
import streamlit as st
from PIL import Image
from streamlit.testing.v1 import AppTest

UI_DIR = Path(__file__).resolve().parent.parent / "src" / "ui"
PAGE = {
    "id": 3,
    "title": "Les chats",
    "topics": ["Art", "Histoire"],
    "content": "# Bonjour",
    "created_at": "2026-01-15T10:00:00Z",
    "updated_at": "2026-02-03T10:00:00Z",
}


def make_png() -> bytes:
    buffer = BytesIO()
    Image.new("RGB", (8, 3)).save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.fixture
def api(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    """Remplace le client de l'API par un mock."""
    monkeypatch.syspath_prepend(str(UI_DIR))
    import resources

    fake = MagicMock()
    fake.get_topics.return_value = [
        {"id": 1, "topic": "Art"},
        {"id": 2, "topic": "Sciences"},
    ]
    fake.get_pages.return_value = [PAGE]
    fake.get_page.return_value = PAGE
    fake.get_page_image.return_value = make_png()
    monkeypatch.setattr(resources, "get_client", lambda: fake)
    resources.load_topics.clear()
    return fake


@pytest.fixture
def switch_page(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    """Enregistre les changements d'écran sans les exécuter."""
    mock = MagicMock(side_effect=lambda *args, **kwargs: st.stop())
    monkeypatch.setattr(st, "switch_page", mock)
    return mock


def open_page(name: str, **params: str) -> AppTest:
    app = AppTest.from_file(str(UI_DIR / name), default_timeout=30)
    for key, value in params.items():
        app.query_params[key] = value
    app.run()
    assert not app.exception
    return app


def click(app: AppTest, label: str) -> None:
    next(b for b in app.button if b.label == label).click().run()
    assert not app.exception


def test_app_opens_home(api: MagicMock) -> None:
    app = open_page("app.py")

    assert app.title[0].value == "📚 Wiki"


def test_app_switches_to_editor(api: MagicMock) -> None:
    app = open_page("app.py")
    click(app, "Nouvelle page")

    assert app.title[0].value == "Nouvelle page"


@pytest.mark.parametrize(
    "error, message",
    [
        (httpx2.ConnectError("refusé"), "injoignable"),
        (
            httpx2.HTTPStatusError(
                "404",
                request=httpx2.Request("GET", "http://api"),
                response=httpx2.Response(404),
            ),
            "n'existe pas",
        ),
    ],
)
def test_app_shows_api_errors(api: MagicMock, error: Exception, message: str) -> None:
    api.get_pages.side_effect = error
    app = open_page("app.py")

    assert message in app.error[0].value


def test_home_sends_search(api: MagicMock) -> None:
    app = open_page("views/home.py")
    app.text_input[0].set_value("chat").run()

    assert len(app.dataframe) == 1
    api.get_pages.assert_called_with(topics=[], search="chat")


def test_page_is_displayed(api: MagicMock) -> None:
    app = open_page("views/page.py", id="3")

    api.get_page.assert_called_once_with(3)
    api.get_page_image.assert_called_once_with(3)
    assert len(app.get("image")) == 1
    assert app.title[0].value == "Les chats"
    assert [t.value for t in app.text] == ["15/01/2026", "03/02/2026"]
    badges = " ".join(m.value for m in app.markdown)
    assert "Art" in badges and "Histoire" in badges
    assert "# Bonjour" in [m.value for m in app.markdown]


def test_page_is_displayed_without_image(api: MagicMock) -> None:
    api.get_page_image.side_effect = httpx2.ConnectError("refusé")
    app = open_page("views/page.py", id="3")

    assert len(app.get("image")) == 0
    assert app.title[0].value == "Les chats"
    assert "# Bonjour" in [m.value for m in app.markdown]


def test_page_without_optional_values(api: MagicMock) -> None:
    api.get_page.return_value = PAGE | {
        "topics": [],
        "content": None,
    }
    app = open_page("views/page.py", id="3")

    assert any("Sans thème" in m.value for m in app.markdown)


@pytest.mark.parametrize("name", ["views/page.py", "views/page_editor.py"])
def test_invalid_id_shows_message(api: MagicMock, name: str) -> None:
    app = open_page(name, id="abc")

    assert "invalide" in app.error[0].value


def test_delete_page(api: MagicMock, switch_page: MagicMock) -> None:
    app = open_page("views/page.py", id="3")
    api.delete_page.assert_not_called()
    click(app, "Confirmer la suppression")

    api.delete_page.assert_called_once_with(3)
    switch_page.assert_called_once_with("views/home.py")


def test_edit_page_keeps_other_values(api: MagicMock, switch_page: MagicMock) -> None:
    app = open_page("views/page_editor.py", id="3")
    app.text_area[0].set_value("Nouveau").run()
    click(app, "Enregistrer")

    api.update_page.assert_called_once_with(
        3,
        {
            "title": "Les chats",
            "topics": ["Art", "Histoire"],
            "content": "Nouveau",
        },
    )
    switch_page.assert_called_once_with("views/page.py", query_params={"id": "3"})


def test_create_page(api: MagicMock, switch_page: MagicMock) -> None:
    api.create_page.return_value = 7
    app = open_page("views/page_editor.py")
    app.text_input[0].set_value("Titre").run()
    app.multiselect[0].set_value(["Art", "Sciences"]).run()
    click(app, "Enregistrer")

    payload = api.create_page.call_args.args[0]
    assert payload["title"] == "Titre"
    assert payload["topics"] == ["Art", "Sciences"]
    switch_page.assert_called_once_with("views/page.py", query_params={"id": "7"})


def test_create_page_without_topic(api: MagicMock, switch_page: MagicMock) -> None:
    app = open_page("views/page_editor.py")
    app.text_input[0].set_value("Titre").run()
    click(app, "Enregistrer")

    assert api.create_page.call_args.args[0]["topics"] == []


def test_create_page_requires_title(api: MagicMock) -> None:
    app = open_page("views/page_editor.py")
    click(app, "Enregistrer")

    assert "obligatoire" in app.error[0].value
    api.create_page.assert_not_called()


def test_topics_are_displayed(api: MagicMock) -> None:
    app = open_page("views/topics.py")

    assert len(app.dataframe) == 1


def test_dashboard_shows_topic_stats(api: MagicMock) -> None:
    api.get_topic_stats.return_value = {
        "pages": 5,
        "pages_without_topic": 1,
        "topics": [
            {"topic": "Art", "pages": 4, "last_updated": "2026-02-03T10:00:00Z"},
            {"topic": "Sciences", "pages": 0, "last_updated": None},
        ],
    }
    app = open_page("views/dashboard.py")

    assert {m.label: m.value for m in app.metric} == {
        "Pages": "5",
        "Thèmes": "2",
        "Pages sans thème": "1",
        "Thèmes inutilisés": "1",
    }
    assert len(app.get("vega_lite_chart")) == 1
    assert len(app.dataframe) == 1


def test_dashboard_without_topics(api: MagicMock) -> None:
    api.get_topic_stats.return_value = {
        "pages": 0,
        "pages_without_topic": 0,
        "topics": [],
    }
    app = open_page("views/dashboard.py")

    assert "Aucun thème" in app.info[0].value
    assert not app.dataframe
