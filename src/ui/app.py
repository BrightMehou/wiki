"""Point d'entrée du wiki : menu et gestion des erreurs de l'API."""

import logging

import httpx2
import streamlit as st
from resources import show_api_error

logging.basicConfig(level=logging.INFO)

st.set_page_config(page_title="Wiki", page_icon="📚", layout="wide")

nav = st.navigation(
    [
        st.Page("views/home.py", title="Wiki", icon="📚", default=True),
        st.Page("views/page.py", title="Page", visibility="hidden"),
        st.Page("views/page_editor.py", title="Éditeur", visibility="hidden"),
        st.Page("views/topics.py", title="Thèmes", icon="🏷️"),
        st.Page("views/dashboard.py", title="Tableau de bord", icon="📊"),
    ]
)

try:
    nav.run()
except httpx2.HTTPError as exc:
    show_api_error(exc)
