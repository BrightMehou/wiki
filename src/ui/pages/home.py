"""Liste et recherche des pages."""

import streamlit as st
from resources import get_client, load_topics

st.title("📚 Wiki")

if st.button("Nouvelle page", icon="➕"):
    st.switch_page("pages/page_editor.py")

search_col, topic_col, user_col = st.columns(3)
search = search_col.text_input("Rechercher")
topics = topic_col.multiselect("Thèmes", [t["topic"] for t in load_topics()])
user = user_col.text_input("Auteur")

pages = get_client().get_pages(topics=topics, user=user, search=search)
if not pages:
    st.info("Aucune page trouvée.")
    st.stop()

st.caption("Sélectionnez une ligne pour ouvrir la page.")
event = st.dataframe(
    pages,
    on_select="rerun",
    selection_mode="single-row",
    hide_index=True,
    column_order=("title", "topic", "pseudo", "publication_date"),
    column_config={
        "title": "Titre",
        "topic": "Thème",
        "pseudo": "Auteur",
        "publication_date": st.column_config.DateColumn(
            "Publication", format="DD/MM/YYYY"
        ),
    },
)
if event.selection.rows:
    page = pages[event.selection.rows[0]]
    st.switch_page("pages/page.py", query_params={"id": str(page["id"])})
