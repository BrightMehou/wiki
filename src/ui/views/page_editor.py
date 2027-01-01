"""Création (/page_editor) ou modification (/page_editor?id=12) d'une page."""

import streamlit as st
from resources import get_client, load_topics

client = get_client()

page_id = st.query_params.get("id")
if page_id is not None and not page_id.isdecimal():
    st.error("Adresse de page invalide.")
    st.stop()

page = client.get_page(int(page_id)) if page_id else None

st.title("Modifier la page" if page else "Nouvelle page")

page_topics = page["topics"] if page else []
topic_options = [t["topic"] for t in load_topics()]
# La liste est en cache : ne pas perdre un thème de la page qui n'y est pas encore.
topic_options += [topic for topic in page_topics if topic not in topic_options]

title_col, topic_col = st.columns(2)
title = title_col.text_input("Titre", value=page["title"] if page else "")
topics = topic_col.multiselect(
    "Thèmes", topic_options, default=page_topics, placeholder="Sans thème"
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
        st.switch_page("views/page.py", query_params={"id": page_id})
    st.switch_page("views/home.py")

if save_col.button("Enregistrer", type="primary"):
    if not title.strip():
        st.error("Le titre est obligatoire.")
        st.stop()

    payload = {"title": title, "topics": topics, "content": content or None}
    if page:
        client.update_page(page["id"], payload)
    else:
        page_id = client.create_page(payload)
    st.switch_page("views/page.py", query_params={"id": str(page_id)})
