"""Ajout et modification des thèmes."""

import logging

import httpx2
import streamlit as st
from resources import get_client, load_topics, show_api_error

logger = logging.getLogger(__name__)

client = get_client()


@st.dialog("Ajouter un thème")
def create_topic() -> None:
    new_topic = st.text_input("Thème")
    if st.button("Ajouter"):
        try:
            topic_id = client.create_topic(new_topic)
        except httpx2.HTTPError as exc:
            show_api_error(exc)
            return
        logger.info("Création du thème %s réussie", topic_id)
        load_topics.clear()
        st.rerun()


st.title("🏷️ Thèmes")

if st.button("Ajouter un thème"):
    create_topic()

topics = load_topics()
event = st.dataframe(
    topics,
    on_select="rerun",
    selection_mode="single-row",
    column_order=("topic",),
)

row = event.selection.rows
if row:
    selected_index = row[0]
    record = topics[selected_index]

    with st.form("Modifier le thème"):
        new_topic = st.text_input("Thème", value=record["topic"])
        submitted = st.form_submit_button("Modifier")

        if submitted:
            with st.spinner("Modification en cours..."):
                client.update_topic(record["id"], new_topic)
                logger.info("Modification du thème %s réussie", record["id"])
                load_topics.clear()
                st.rerun()
