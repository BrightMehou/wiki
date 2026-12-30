"""Lecture d'une page : /page?id=12"""

from datetime import date, datetime

import streamlit as st
from resources import get_client

client = get_client()

page_id = st.query_params.get("id", "")
if not page_id.isdecimal():
    st.error("Adresse de page invalide.")
    st.stop()

page = client.get_page(int(page_id))

back_col, edit_col, delete_col = st.columns(3)
if back_col.button("Retour à la liste", icon="⬅️"):
    st.switch_page("pages/home.py")
if edit_col.button("Modifier", icon="✏️"):
    st.switch_page("pages/page_editor.py", query_params={"id": page_id})
with delete_col.popover("Supprimer", icon="🗑️"):
    st.write("Cette suppression est définitive.")
    if st.button("Confirmer la suppression", type="primary"):
        client.delete_page(page["id"])
        st.switch_page("pages/home.py")

st.title(page["title"])
details = [page["topic"] or "Sans thème", f"Auteur : {page['pseudo']}"]
if page["publication_date"]:
    details.append(f"{date.fromisoformat(page['publication_date']):%d/%m/%Y}")
st.caption(" · ".join(details))
if page["editor"]:
    updated_at = datetime.fromisoformat(page["updated_at"])
    st.caption(f"Modifiée par {page['editor']} le {updated_at:%d/%m/%Y}")

st.markdown(page["content"] or "*Cette page est vide.*")
