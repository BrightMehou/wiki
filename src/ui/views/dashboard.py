"""Tableau de bord : activité du wiki et statistiques sur les thèmes."""

import streamlit as st
from resources import get_client

BLUE = "#257de0"


def show_months(months: list[dict], field: str, label: str) -> None:
    """Barres verticales : une mesure par mois."""
    rows = [
        {"month": f"{m['month'][5:7]}/{m['month'][:4]}", field: m[field]}
        for m in months
    ]
    st.vega_lite_chart(
        rows,
        {
            "height": 220,
            "mark": {
                "type": "bar",
                "color": BLUE,
                "cornerRadiusEnd": 4,
                "width": {"band": 0.7},
            },
            "encoding": {
                "x": {
                    "field": "month",
                    "type": "ordinal",
                    "sort": None,
                    "title": None,
                    "axis": {"labelAngle": -45},
                },
                "y": {
                    "field": field,
                    "type": "quantitative",
                    "title": None,
                    "axis": {"tickMinStep": 1, "format": "d"},
                },
                "tooltip": [
                    {"field": "month", "type": "nominal", "title": "Mois"},
                    {"field": field, "type": "quantitative", "title": label},
                ],
            },
        },
    )


def show_top_pages(pages: list[dict], field: str, label: str) -> None:
    """Classement de pages. Sélectionner une ligne ouvre la page."""
    if not pages:
        st.info("Aucune donnée pour l'instant.")
        return
    event = st.dataframe(
        pages,
        key=f"top_{field}",
        on_select="rerun",
        selection_mode="single-row",
        hide_index=True,
        column_order=("title", field),
        column_config={
            "title": "Titre",
            field: st.column_config.ProgressColumn(
                label,
                format="%d",
                min_value=0,
                max_value=pages[0][field],
                color=BLUE,
            ),
        },
    )
    if event.selection.rows:
        page = pages[event.selection.rows[0]]
        st.switch_page("views/page.py", query_params={"id": str(page["id"])})


st.title("📊 Tableau de bord")

stats = get_client().get_topic_stats()
activity = get_client().get_activity_stats()
topics = stats["topics"]
unused = [t["topic"] for t in topics if t["pages"] == 0]

with st.container(horizontal=True):
    st.metric("Pages", stats["pages"], border=True)
    st.metric("Thèmes", len(topics), border=True)
    st.metric("Pages sans thème", stats["pages_without_topic"], border=True)
    st.metric("Thèmes inutilisés", len(unused), border=True)

with st.container(horizontal=True):
    st.metric("Vues", activity["views"], border=True)
    st.metric("Vues sur 30 jours", activity["recent_views"], border=True)
    st.metric("Modifications sur 30 jours", activity["recent_changes"], border=True)
    st.metric("Pages jamais vues", activity["pages_never_viewed"], border=True)

st.header("Activité")
st.caption(
    "Les graphiques couvrent les 12 derniers mois, dont le mois en cours, incomplet. "
    "Dans les classements, sélectionnez une ligne pour ouvrir la page."
)
views_col, changes_col = st.columns(2)
with views_col:
    st.subheader("Vues par mois")
    show_months(activity["months"], "views", "Vues")
    st.subheader("Pages les plus vues")
    show_top_pages(activity["most_viewed"], "views", "Vues")
with changes_col:
    st.subheader("Modifications par mois")
    show_months(activity["months"], "changes", "Modifications")
    st.subheader("Pages les plus modifiées")
    show_top_pages(activity["most_changed"], "changes", "Modifications")

st.header("Thèmes")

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
            {"mark": {"type": "bar", "color": BLUE, "cornerRadiusEnd": 4}},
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
    column_order=("topic", "pages", "views", "changes", "last_updated"),
    column_config={
        "topic": "Thème",
        "pages": "Pages",
        "views": "Vues",
        "changes": "Modifications",
        "last_updated": st.column_config.DatetimeColumn(
            "Dernière modification d'une page", format="DD/MM/YYYY"
        ),
    },
)
