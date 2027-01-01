"""Historique du contenu d'une page : /page_history?id=12"""

from datetime import datetime
from difflib import unified_diff
from zoneinfo import ZoneInfo

import streamlit as st
from resources import get_client

client = get_client()

page_id = st.query_params.get("id", "")
if not page_id.isdecimal():
    st.error("Adresse de page invalide.")
    st.stop()


def format_date(value: str) -> str:
    """Date et heure dans le fuseau du navigateur."""
    timezone = ZoneInfo(st.context.timezone or "UTC")
    return f"{datetime.fromisoformat(value).astimezone(timezone):%d/%m/%Y %H:%M}"


def to_lines(version: dict) -> list[str]:
    return (version["content"] or "").splitlines()


page = client.get_page(int(page_id))
versions = {v["version"]: v for v in client.get_page_versions(int(page_id))}
current = max(versions)


def format_version(number: int) -> str:
    label = f"Version {number} du {format_date(versions[number]['created_at'])}"
    return f"{label} (actuelle)" if number == current else label


if st.button("Retour à la page", icon=":material/arrow_back:", type="tertiary"):
    st.switch_page("views/page.py", query_params={"id": page_id})

st.title(f"Historique : {page['title']}")

number = st.selectbox("Version", list(versions), format_func=format_version)
version = client.get_page_version(int(page_id), number)

if number != current:
    if st.button("Restaurer cette version", icon=":material/history:", type="primary"):
        client.restore_page_version(int(page_id), number)
        st.switch_page("views/page.py", query_params={"id": page_id})
    st.caption(
        "Les versions suivantes sont conservées. Le titre et les thèmes ne changent pas."
    )

diff_tab, content_tab = st.tabs(["Modifications", "Contenu"])

with diff_tab:
    if number == 1:
        st.info("C'est la première version de la page.")
    else:
        previous = client.get_page_version(int(page_id), number - 1)
        diff = unified_diff(
            to_lines(previous),
            to_lines(version),
            fromfile=f"version {number - 1}",
            tofile=f"version {number}",
            lineterm="",
        )
        st.code("\n".join(diff), language="diff", wrap_lines=True)

with content_tab:
    st.markdown(version["content"] or "*Cette page est vide.*")
