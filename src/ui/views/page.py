"""Lecture d'une page : /page?id=12"""

import logging
from datetime import datetime

import httpx2
import streamlit as st
from resources import get_client

logger = logging.getLogger(__name__)

client = get_client()

page_id = st.query_params.get("id", "")
if not page_id.isdecimal():
    st.error("Adresse de page invalide.")
    st.stop()

page = client.get_page(int(page_id))

with st.container(horizontal=True):
    if st.button("Retour à la liste", icon=":material/arrow_back:", type="tertiary"):
        st.switch_page("views/home.py")
    st.space("stretch")
    if st.button("Modifier", icon=":material/edit:"):
        st.switch_page("views/page_editor.py", query_params={"id": page_id})
    with st.popover("Supprimer", icon=":material/delete:"):
        st.write("Cette suppression est définitive.")
        if st.button("Confirmer la suppression", type="primary"):
            client.delete_page(page["id"])
            st.switch_page("views/home.py")

st.title(page["title"])

image_col, info_col = st.columns([3, 1])
try:
    image_col.image(client.get_page_image(page["id"]), width="stretch")
except httpx2.HTTPError as exc:
    # La bannière est décorative : son absence ne doit pas masquer la page.
    logger.warning("Bannière de la page %s indisponible : %s", page["id"], exc)

with info_col.container(border=True, height="stretch"):
    st.caption(":material/sell: Thèmes")
    with st.container(horizontal=True, gap="small"):
        for topic in page["topics"]:
            st.badge(topic)
        if not page["topics"]:
            st.badge("Sans thème", color="gray")

    st.caption(":material/calendar_add_on: Créée le")
    st.text(f"{datetime.fromisoformat(page['created_at']):%d/%m/%Y}")
    st.caption(":material/edit_calendar: Modifiée le")
    st.text(f"{datetime.fromisoformat(page['updated_at']):%d/%m/%Y}")

st.markdown(page["content"] or "*Cette page est vide.*")
