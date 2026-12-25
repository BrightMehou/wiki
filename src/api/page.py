from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import bindparam, tstring
from sqlalchemy.engine import Connection

from src.db.connection import get_db


class pageBase(BaseModel):
    title: str
    user_id: int = Field(..., description="ID de l'utilisateur dans la base")
    publication_date: date
    topic: str


class pageCreate(pageBase):
    pass


class pageUpdate(pageBase):
    pass


class pageOut(BaseModel):
    id: int
    title: str
    pseudo: str
    publication_date: date
    topic: str


def check_topic_exists(connection: Connection, topic_name: str) -> bool:
    query = t"SELECT id FROM topic WHERE topic = {topic_name};"
    result = connection.execute(tstring(query))
    return result.fetchone()


def check_author_exists(connection: Connection, user_id: int) -> bool:
    query = t"SELECT id FROM users WHERE id = {user_id};"
    result = connection.execute(tstring(query))
    return result.fetchone()


page_router = APIRouter(prefix="/page", tags=["page"])


@page_router.get("/", response_model=list[pageOut])
def load_pages(
    connection: Annotated[Connection, Depends(get_db)],
    topics: Annotated[list[str] | None, Query()] = None,
    user: str | None = None,
):
    query = t"""
    SELECT p.id, p.title, u.pseudo AS pseudo, p.publication_date, lt.topic
    FROM page p
    JOIN users u ON p.user_id = u.id
    JOIN topic lt ON p.topic_id = lt.id
    WHERE 1=1
    """

    if topics:
        topics_param = bindparam("topics", topics, expanding=True)
        query += t" AND lt.topic IN {topics_param}"

    if user:
        user_pattern = f"%{user}%"
        query += t" AND u.pseudo ILIKE {user_pattern}"

    query += t" LIMIT 1000;"

    result = connection.execute(tstring(query))
    return result.mappings().all()


@page_router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    response_model=dict[str, int],
)
def create_page(page: pageCreate, connection: Annotated[Connection, Depends(get_db)]):
    topic_row = check_topic_exists(connection, page.topic)

    if topic_row is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Invalid topic: '{page.topic}' does not exist.",
        )

    author_row = check_author_exists(connection, page.user_id)
    if author_row is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Invalid author: '{page.user_id}' does not exist.",
        )

    query = t"""
    INSERT INTO page (
        user_id, title, publication_date, topic_id
    )
    VALUES (
        {page.user_id}, {page.title}, {page.publication_date}, {topic_row.id}
    ) RETURNING id;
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
    topic_row = check_topic_exists(connection, page.topic)

    if topic_row is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Invalid topic: '{page.topic}' does not exist.",
        )

    author_row = check_author_exists(connection, page.user_id)

    if author_row is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Invalid author: '{page.user_id}' does not exist.",
        )

    query = t"""
    UPDATE page
    SET user_id = {page.user_id},
        title = {page.title},
        publication_date = {page.publication_date},
        topic_id = {topic_row.id}
    WHERE id = {page_id};
    """
    result = connection.execute(tstring(query))
    connection.commit()

    if result.rowcount == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No page found with ID {page_id}.",
        )
