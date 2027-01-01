from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import bindparam, text, tstring
from sqlalchemy.engine import Connection

from src.db.connection import get_db

TopicName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class pageBase(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    topics: list[TopicName]
    content: str | None


class pageCreate(pageBase):
    topics: list[TopicName] = Field(default_factory=list)
    content: str | None = None


class pageUpdate(pageBase):
    # Champs à envoyer explicitement, même vides : un oubli ne doit rien effacer.
    pass


class pageOut(BaseModel):
    id: int
    title: str
    topics: list[str]
    updated_at: datetime
    views: int
    last_viewed_at: datetime | None


class pageDetail(pageOut):
    created_at: datetime
    content: str | None


def get_topic_ids(connection: Connection, topic_names: list[str]) -> list[int]:
    """Retourne les ID des thèmes, sans doublon. Refuse les thèmes inconnus."""
    if not topic_names:
        return []

    names = bindparam("names", topic_names, expanding=True)
    query = t"SELECT id, topic FROM topic WHERE topic IN {names};"
    rows = connection.execute(tstring(query)).all()

    known = {row.topic for row in rows}
    for name in topic_names:
        if name not in known:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Invalid topic: '{name}' does not exist.",
            )
    return [row.id for row in rows]


def add_topics(connection: Connection, page_id: int, topic_ids: list[int]) -> None:
    if topic_ids:
        connection.execute(
            text("INSERT INTO page_topic (page_id, topic_id) VALUES (:page, :topic)"),
            [{"page": page_id, "topic": topic_id} for topic_id in topic_ids],
        )


page_router = APIRouter(prefix="/page", tags=["page"])


@page_router.get("/", response_model=list[pageOut])
def load_pages(
    connection: Annotated[Connection, Depends(get_db)],
    topics: Annotated[list[str] | None, Query()] = None,
    search: str | None = None,
):
    query = t"""
    SELECT p.id, p.title, p.updated_at,
        ARRAY(
            SELECT lt.topic
            FROM page_topic pt
            JOIN topic lt ON lt.id = pt.topic_id
            WHERE pt.page_id = p.id
            ORDER BY lt.topic
        ) AS topics,
        (SELECT COUNT(*) FROM page_view pv WHERE pv.page_id = p.id) AS views,
        (
            SELECT MAX(pv.viewed_at) FROM page_view pv WHERE pv.page_id = p.id
        ) AS last_viewed_at
    FROM page p
    WHERE 1=1
    """

    if topics:
        topics_param = bindparam("topics", topics, expanding=True)
        # Au moins un des thèmes demandés.
        query += t"""
        AND EXISTS (
            SELECT 1
            FROM page_topic pt
            JOIN topic lt ON lt.id = pt.topic_id
            WHERE pt.page_id = p.id AND lt.topic IN {topics_param}
        )
        """

    if search:
        search_pattern = f"%{search}%"
        query += (
            t" AND (p.title ILIKE {search_pattern} OR p.content ILIKE {search_pattern})"
        )

    query += t" ORDER BY p.updated_at DESC, p.id DESC LIMIT 1000;"

    result = connection.execute(tstring(query))
    return result.mappings().all()


@page_router.get("/{page_id}", response_model=pageDetail)
def get_page(page_id: int, connection: Annotated[Connection, Depends(get_db)]):
    query = t"""
    SELECT p.id, p.title, p.content, p.created_at, p.updated_at,
        ARRAY(
            SELECT lt.topic
            FROM page_topic pt
            JOIN topic lt ON lt.id = pt.topic_id
            WHERE pt.page_id = p.id
            ORDER BY lt.topic
        ) AS topics,
        (SELECT COUNT(*) FROM page_view pv WHERE pv.page_id = p.id) AS views,
        (
            SELECT MAX(pv.viewed_at) FROM page_view pv WHERE pv.page_id = p.id
        ) AS last_viewed_at
    FROM page p
    WHERE p.id = {page_id};
    """
    row = connection.execute(tstring(query)).mappings().first()

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No page found with ID {page_id}.",
        )
    return row


@page_router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    response_model=dict[str, int],
)
def create_page(page: pageCreate, connection: Annotated[Connection, Depends(get_db)]):
    topic_ids = get_topic_ids(connection, page.topics)

    query = t"""
    INSERT INTO page (title, content)
    VALUES ({page.title}, {page.content}) RETURNING id;
    """
    new_id = connection.execute(tstring(query)).scalar_one()
    add_topics(connection, new_id, topic_ids)
    connection.commit()

    return {"id": new_id}


@page_router.put("/{page_id}", status_code=status.HTTP_204_NO_CONTENT)
def update_page(
    page_id: int,
    page: pageUpdate,
    connection: Annotated[Connection, Depends(get_db)],
):
    topic_ids = get_topic_ids(connection, page.topics)

    query = t"""
    UPDATE page
    SET title = {page.title},
        content = {page.content}
    WHERE id = {page_id};
    """
    result = connection.execute(tstring(query))

    if result.rowcount == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No page found with ID {page_id}.",
        )

    connection.execute(tstring(t"DELETE FROM page_topic WHERE page_id = {page_id};"))
    add_topics(connection, page_id, topic_ids)
    connection.commit()


@page_router.delete("/{page_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_page(page_id: int, connection: Annotated[Connection, Depends(get_db)]):
    query = t"DELETE FROM page WHERE id = {page_id};"
    result = connection.execute(tstring(query))

    if result.rowcount == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No page found with ID {page_id}.",
        )
    connection.commit()
