"""Tableau de bord : statistiques sur les thèmes."""

import streamlit as st
from resources import get_client

st.title("📊 Tableau de bord")

stats = get_client().get_topic_stats()
topics = stats["topics"]
unused = [t["topic"] for t in topics if t["pages"] == 0]

with st.container(horizontal=True):
    st.metric("Pages", stats["pages"], border=True)
    st.metric("Thèmes", len(topics), border=True)
    st.metric("Pages sans thème", stats["pages_without_topic"], border=True)
    st.metric("Thèmes inutilisés", len(unused), border=True)

if not topics:
    st.info("Aucun thème pour l'instant.")
    st.stop()

st.subheader("Pages par thème")
st.caption("Une page qui a plusieurs thèmes est comptée dans chacun d'eux.")
st.vega_lite_chart(
    topics,
    {
        "height": {"step": 28},
        "encoding": {
            # L'API trie déjà du thème le plus utilisé au moins utilisé.
            "y": {"field": "topic", "type": "nominal", "sort": None, "title": None},
            "x": {"field": "pages", "type": "quantitative", "axis": None},
            "tooltip": [
                {"field": "topic", "type": "nominal", "title": "Thème"},
                {"field": "pages", "type": "quantitative", "title": "Pages"},
            ],
        },
        "layer": [
            {"mark": {"type": "bar", "color": "#257de0", "cornerRadiusEnd": 4}},
            {
                # Gris lisible sur le thème clair comme sur le thème sombre.
                "mark": {"type": "text", "align": "left", "dx": 6, "color": "#808495"},
                "encoding": {"text": {"field": "pages", "type": "quantitative"}},
            },
        ],
    },
)

st.subheader("Détail")
st.dataframe(
    topics,
    hide_index=True,
    column_order=("topic", "pages", "last_updated"),
    column_config={
        "topic": "Thème",
        "pages": "Pages",
        "last_updated": st.column_config.DatetimeColumn(
            "Dernière modification d'une page", format="DD/MM/YYYY"
        ),
    },
)
