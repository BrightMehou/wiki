from pathlib import Path
from unittest.mock import MagicMock

import httpx2
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

UI_DIR = Path(__file__).resolve().parent.parent / "src" / "ui"
PAGE = {
    "id": 3,
    "title": "Les chats",
    "pseudo": "ada",
    "publication_date": "2026-01-02",
    "topic": "Art",
    "content": "# Bonjour",
    "editor": "bob",
    "updated_at": "2026-02-03T10:00:00Z",
}


@pytest.fixture
def api(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    """Remplace le client de l'API par un mock."""
    monkeypatch.syspath_prepend(str(UI_DIR))
    import resources

    fake = MagicMock()
    fake.get_topics.return_value = [{"id": 1, "topic": "Art"}]
    fake.get_users.return_value = [
        {"id": 1, "pseudo": "ada", "email": "ada@example.com"},
        {"id": 2, "pseudo": "bob", "email": "bob@example.com"},
    ]
    fake.get_pages.return_value = [PAGE]
    fake.get_page.return_value = PAGE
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
    app = open_page("pages/home.py")
    app.text_input[0].set_value("chat").run()

    assert len(app.dataframe) == 1
    api.get_pages.assert_called_with(topics=[], user="", search="chat")


def test_page_is_displayed(api: MagicMock) -> None:
    app = open_page("pages/page.py", id="3")

    api.get_page.assert_called_once_with(3)
    assert app.title[0].value == "Les chats"
    assert app.caption[0].value == "Art · Auteur : ada · 02/01/2026"
    assert app.caption[1].value == "Modifiée par bob le 03/02/2026"
    assert "# Bonjour" in [m.value for m in app.markdown]


def test_page_without_optional_values(api: MagicMock) -> None:
    api.get_page.return_value = PAGE | {
        "topic": None,
        "publication_date": None,
        "content": None,
        "editor": None,
    }
    app = open_page("pages/page.py", id="3")

    assert app.caption[0].value == "Sans thème · Auteur : ada"
    assert len(app.caption) == 1


@pytest.mark.parametrize("name", ["pages/page.py", "pages/page_editor.py"])
def test_invalid_id_shows_message(api: MagicMock, name: str) -> None:
    app = open_page(name, id="abc")

    assert "invalide" in app.error[0].value


def test_delete_page(api: MagicMock, switch_page: MagicMock) -> None:
    app = open_page("pages/page.py", id="3")
    api.delete_page.assert_not_called()
    click(app, "Confirmer la suppression")

    api.delete_page.assert_called_once_with(3)
    switch_page.assert_called_once_with("pages/home.py")


def test_edit_page_keeps_other_values(api: MagicMock, switch_page: MagicMock) -> None:
    app = open_page("pages/page_editor.py", id="3")
    app.text_area[0].set_value("Nouveau").run()
    app.selectbox[0].set_value(2).run()
    click(app, "Enregistrer")

    api.update_page.assert_called_once_with(
        3,
        {
            "title": "Les chats",
            "editor_id": 2,
            "topic": "Art",
            "publication_date": "2026-01-02",
            "content": "Nouveau",
        },
    )
    switch_page.assert_called_once_with("pages/page.py", query_params={"id": "3"})


def test_create_page(api: MagicMock, switch_page: MagicMock) -> None:
    api.create_page.return_value = 7
    app = open_page("pages/page_editor.py")
    app.text_input[0].set_value("Titre").run()
    app.selectbox[0].set_value(1).run()
    click(app, "Enregistrer")

    payload = api.create_page.call_args.args[0]
    assert payload["title"] == "Titre"
    assert payload["user_id"] == 1
    assert payload["topic"] is None
    switch_page.assert_called_once_with("pages/page.py", query_params={"id": "7"})


def test_edit_page_requires_editor(api: MagicMock) -> None:
    app = open_page("pages/page_editor.py", id="3")
    click(app, "Enregistrer")

    assert "obligatoires" in app.error[0].value
    api.update_page.assert_not_called()


def test_create_page_requires_title_and_author(api: MagicMock) -> None:
    app = open_page("pages/page_editor.py")
    click(app, "Enregistrer")

    assert "obligatoires" in app.error[0].value
    api.create_page.assert_not_called()


def test_admin_is_displayed(api: MagicMock) -> None:
    app = open_page("pages/admin.py")

    assert len(app.dataframe) == 2
