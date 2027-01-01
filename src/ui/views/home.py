"""Liste et recherche des pages."""

import streamlit as st
from resources import get_client, load_topics

st.title("📚 Wiki")

if st.button("Nouvelle page", icon="➕"):
    st.switch_page("views/page_editor.py")

search_col, topic_col = st.columns(2)
search = search_col.text_input("Rechercher")
topics = topic_col.multiselect("Thèmes", [t["topic"] for t in load_topics()])

pages = get_client().get_pages(topics=topics, search=search)
if not pages:
    st.info("Aucune page trouvée.")
    st.stop()

st.caption("Sélectionnez une ligne pour ouvrir la page.")
event = st.dataframe(
    pages,
    on_select="rerun",
    selection_mode="single-row",
    hide_index=True,
    column_order=("title", "topics", "updated_at", "views", "last_viewed_at"),
    column_config={
        "title": "Titre",
        "topics": st.column_config.ListColumn("Thèmes"),
        "updated_at": st.column_config.DatetimeColumn(
            "Modifiée le", format="DD/MM/YYYY"
        ),
        "views": "Vues",
        "last_viewed_at": st.column_config.DatetimeColumn(
            "Vue le", format="DD/MM/YYYY"
        ),
    },
)
if event.selection.rows:
    page = pages[event.selection.rows[0]]
    st.switch_page("views/page.py", query_params={"id": str(page["id"])})
