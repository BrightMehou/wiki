import streamlit as st
from resources import get_client, load_topics

st.set_page_config(page_title="Wiki", page_icon="📚", layout="wide")
st.title("📚 Wiki")

try:
    topics = load_topics()

    topic_selectionnes = st.multiselect(
        "Choisissez un thème :",
        options=[t["topic"] for t in topics],
    )

    user = st.text_input("Auteur (pseudoe)")

    pages = get_client().get_pages(topics=topic_selectionnes, user=user)
    st.dataframe(pages)

except Exception as e:
    st.error(f"Erreur: {e}")
