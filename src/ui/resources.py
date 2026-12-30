"""Ressources Streamlit partagées entre les pages."""

import logging
import os

import httpx2
import streamlit as st
from api_client import WikiClient

logger = logging.getLogger(__name__)


@st.cache_resource
def get_client() -> WikiClient:
    return WikiClient(os.getenv("API_BASE_URL", "http://localhost:8000"))


@st.cache_data
def load_topics() -> list[dict]:
    return get_client().get_topics()


def show_api_error(exc: httpx2.HTTPError) -> None:
    """Affiche un message clair quand un appel à l'API échoue."""
    logger.error("Erreur de l'API : %s", exc)

    if not isinstance(exc, httpx2.HTTPStatusError):
        st.error("L'API est injoignable. Réessayez dans un instant.")
    elif exc.response.status_code == 404:
        st.error("Cet élément n'existe pas ou a été supprimé.")
    else:
        st.error(f"L'API a refusé la demande : {exc.response.text}")
