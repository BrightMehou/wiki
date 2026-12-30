from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import bindparam, tstring
from sqlalchemy.engine import Connection

from src.db.connection import get_db


class pageBase(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    topic: str | None = Field(min_length=1)
    content: str | None


class pageCreate(pageBase):
    topic: str | None = Field(default=None, min_length=1)
    content: str | None = None


class pageUpdate(pageBase):
    # Champs à envoyer explicitement, même à null : un oubli ne doit rien effacer.
    pass


class pageOut(BaseModel):
    id: int
    title: str
    topic: str | None
    updated_at: datetime


class pageDetail(pageOut):
    content: str | None


def get_topic_id(connection: Connection, topic_name: str | None) -> int | None:
    """Retourne l'ID du thème, ou None si la page n'a pas de thème."""
    if topic_name is None:
        return None

    query = t"SELECT id FROM topic WHERE topic = {topic_name};"
    topic_row = connection.execute(tstring(query)).fetchone()

    if topic_row is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Invalid topic: '{topic_name}' does not exist.",
        )
    return topic_row.id


page_router = APIRouter(prefix="/page", tags=["page"])


@page_router.get("/", response_model=list[pageOut])
def load_pages(
    connection: Annotated[Connection, Depends(get_db)],
    topics: Annotated[list[str] | None, Query()] = None,
    search: str | None = None,
):
    query = t"""
    SELECT p.id, p.title, lt.topic, p.updated_at
    FROM page p
    LEFT JOIN topic lt ON p.topic_id = lt.id
    WHERE 1=1
    """

    if topics:
        topics_param = bindparam("topics", topics, expanding=True)
        query += t" AND lt.topic IN {topics_param}"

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
    SELECT p.id, p.title, lt.topic, p.content, p.updated_at
    FROM page p
    LEFT JOIN topic lt ON p.topic_id = lt.id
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
    topic_id = get_topic_id(connection, page.topic)

    query = t"""
    INSERT INTO page (title, topic_id, content)
    VALUES ({page.title}, {topic_id}, {page.content}) RETURNING id;
    """
    result = connection.execute(tstring(query))
    connection.commit()

    new_id = result.scalar()

    return {"id": new_id}


@page_router.put("/{page_id}", status_code=status.HTTP_204_NO_CONTENT)
def update_page(
    page_id: int,
    page: pageUpdate,
    connection: Annotated[Connection, Depends(get_db)],
):
    topic_id = get_topic_id(connection, page.topic)

    query = t"""
    UPDATE page
    SET title = {page.title},
        topic_id = {topic_id},
        content = {page.content}
    WHERE id = {page_id};
    """
    result = connection.execute(tstring(query))
    connection.commit()

    if result.rowcount == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No page found with ID {page_id}.",
        )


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
