"""Création (/page_editor) ou modification (/page_editor?id=12) d'une page."""

from datetime import date

import streamlit as st
from resources import get_client, load_topics

client = get_client()

page_id = st.query_params.get("id")
if page_id is not None and not page_id.isdecimal():
    st.error("Adresse de page invalide.")
    st.stop()

page = client.get_page(int(page_id)) if page_id else None

st.title("Modifier la page" if page else "Nouvelle page")
if page:
    st.caption(f"Auteur : {page['pseudo']}")

users = {u["id"]: u["pseudo"] for u in client.get_users()}
if not users:
    st.warning("Ajoutez d'abord un utilisateur dans l'administration.")
    st.stop()
topics = [t["topic"] for t in load_topics()]

if page:
    topic_index = topics.index(page["topic"]) if page["topic"] in topics else None
    published = page["publication_date"]
    publication_date = date.fromisoformat(published) if published else None
else:
    topic_index, publication_date = None, date.today()

title = st.text_input("Titre", value=page["title"] if page else "")
user_col, topic_col, date_col = st.columns(3)
user_id = user_col.selectbox(
    "Modifiée par" if page else "Auteur",
    list(users),
    index=None,
    format_func=users.get,
    placeholder="Choisir un utilisateur",
)
topic = topic_col.selectbox(
    "Thème", topics, index=topic_index, placeholder="Sans thème"
)
publication_date = date_col.date_input(
    "Publication",
    value=publication_date,
    min_value=date(1900, 1, 1),
    max_value=date(2100, 12, 31),
    format="DD/MM/YYYY",
)

write_tab, preview_tab = st.tabs(["Écrire", "Aperçu"])
content = write_tab.text_area(
    "Contenu (Markdown)",
    value=(page["content"] or "") if page else "",
    height=400,
)
preview_tab.markdown(content or "*Rien à afficher.*")

save_col, cancel_col = st.columns(2)
if cancel_col.button("Annuler"):
    if page:
        st.switch_page("pages/page.py", query_params={"id": page_id})
    st.switch_page("pages/home.py")

if save_col.button("Enregistrer", type="primary"):
    if not title.strip() or user_id is None:
        st.error("Le titre et l'utilisateur sont obligatoires.")
        st.stop()

    payload = {
        "title": title,
        "topic": topic,
        "publication_date": publication_date and publication_date.isoformat(),
        "content": content or None,
    }
    if page:
        client.update_page(page["id"], payload | {"editor_id": user_id})
    else:
        page_id = client.create_page(payload | {"user_id": user_id})
    st.switch_page("pages/page.py", query_params={"id": str(page_id)})
