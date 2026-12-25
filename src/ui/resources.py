"""Ressources Streamlit partagées entre les pages."""

import os

import streamlit as st
from api_client import WikiClient


@st.cache_resource
def get_client() -> WikiClient:
    return WikiClient(os.getenv("API_BASE_URL", "http://localhost:8000"))


@st.cache_data
def load_topics() -> list[dict]:
    return get_client().get_topics()
