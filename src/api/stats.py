"""Statistiques du wiki, affichées dans le tableau de bord."""

from datetime import date, datetime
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
    views: int
    changes: int


class TopicStats(BaseModel):
    pages: int
    pages_without_topic: int
    topics: list[TopicStat]


class MonthStat(BaseModel):
    month: date
    views: int
    changes: int


class PageStat(BaseModel):
    id: int
    title: str
    views: int
    changes: int


class ActivityStats(BaseModel):
    views: int
    recent_views: int
    recent_changes: int
    pages_never_viewed: int
    months: list[MonthStat]
    most_viewed: list[PageStat]
    most_changed: list[PageStat]


# Vues et modifications de chaque page. La version 1 est la création, pas une modification.
PAGE_COUNTS = """
    SELECT p.id, p.title, p.updated_at,
        (SELECT COUNT(*) FROM page_view v WHERE v.page_id = p.id) AS views,
        (
            SELECT COUNT(*) FROM page_version v
            WHERE v.page_id = p.id AND v.version > 1
        ) AS changes
    FROM page p
"""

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
    topics_query = f"""
    WITH counts AS ({PAGE_COUNTS})
    SELECT t.topic, COUNT(p.id) AS pages, MAX(p.updated_at) AS last_updated,
        COALESCE(SUM(p.views), 0) AS views,
        COALESCE(SUM(p.changes), 0) AS changes
    FROM topic t
    LEFT JOIN page_topic pt ON pt.topic_id = t.id
    LEFT JOIN counts p ON p.id = pt.page_id
    GROUP BY t.id
    ORDER BY COUNT(p.id) DESC, t.topic;
    """
    totals = connection.execute(text(totals_query)).mappings().one()
    topics = connection.execute(text(topics_query)).mappings().all()
    return {**totals, "topics": topics}


@stats_router.get("/activity", response_model=ActivityStats)
def get_activity_stats(connection: Annotated[Connection, Depends(get_db)]):
    """Vues et modifications : totaux, 12 derniers mois et pages en tête."""
    totals_query = """
    SELECT
        (SELECT COUNT(*) FROM page_view) AS views,
        (
            SELECT COUNT(*) FROM page_view
            WHERE viewed_at >= NOW() - INTERVAL '30 days'
        ) AS recent_views,
        (
            SELECT COUNT(*) FROM page_version
            WHERE version > 1 AND created_at >= NOW() - INTERVAL '30 days'
        ) AS recent_changes,
        (
            SELECT COUNT(*) FROM page p
            WHERE NOT EXISTS (SELECT 1 FROM page_view v WHERE v.page_id = p.id)
        ) AS pages_never_viewed;
    """
    # generate_series : garder aussi les mois sans activité.
    months_query = """
    SELECT CAST(m.month AS date) AS month,
        (
            SELECT COUNT(*) FROM page_view
            WHERE viewed_at >= m.month AND viewed_at < m.month + INTERVAL '1 month'
        ) AS views,
        (
            SELECT COUNT(*) FROM page_version
            WHERE version > 1
                AND created_at >= m.month
                AND created_at < m.month + INTERVAL '1 month'
        ) AS changes
    FROM generate_series(
        date_trunc('month', NOW()) - INTERVAL '11 months',
        date_trunc('month', NOW()),
        INTERVAL '1 month'
    ) AS m(month)
    ORDER BY m.month;
    """

    def top_pages(column: str) -> str:
        return f"""
        WITH counts AS ({PAGE_COUNTS})
        SELECT id, title, views, changes
        FROM counts
        WHERE {column} > 0
        ORDER BY {column} DESC, title, id
        LIMIT 10;
        """

    return {
        **connection.execute(text(totals_query)).mappings().one(),
        "months": connection.execute(text(months_query)).mappings().all(),
        "most_viewed": connection.execute(text(top_pages("views"))).mappings().all(),
        "most_changed": connection.execute(text(top_pages("changes"))).mappings().all(),
    }
