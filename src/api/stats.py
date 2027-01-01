"""Statistiques du wiki, affichées dans le tableau de bord."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.engine import Connection

from src.db.connection import get_db


class TopicStat(BaseModel):
    topic: str
    pages: int
    last_updated: datetime | None


class TopicStats(BaseModel):
    pages: int
    pages_without_topic: int
    topics: list[TopicStat]


stats_router = APIRouter(prefix="/stats", tags=["stats"])


@stats_router.get("/topics", response_model=TopicStats)
def get_topic_stats(connection: Annotated[Connection, Depends(get_db)]):
    """Statistiques des thèmes, du plus utilisé au moins utilisé."""
    totals_query = """
    SELECT COUNT(*) AS pages,
        COUNT(*) FILTER (
            WHERE NOT EXISTS (SELECT 1 FROM page_topic pt WHERE pt.page_id = p.id)
        ) AS pages_without_topic
    FROM page p;
    """
    # LEFT JOIN : garder aussi les thèmes qui n'ont aucune page.
    topics_query = """
    SELECT t.topic, COUNT(p.id) AS pages, MAX(p.updated_at) AS last_updated
    FROM topic t
    LEFT JOIN page_topic pt ON pt.topic_id = t.id
    LEFT JOIN page p ON p.id = pt.page_id
    GROUP BY t.id
    ORDER BY COUNT(p.id) DESC, t.topic;
    """
    totals = connection.execute(text(totals_query)).mappings().one()
    topics = connection.execute(text(topics_query)).mappings().all()
    return {**totals, "topics": topics}
