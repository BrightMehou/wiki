from datetime import date, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import bindparam, tstring
from sqlalchemy.engine import Connection

from src.db.connection import get_db


class pageBase(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    publication_date: date | None
    topic: str | None = Field(min_length=1)
    content: str | None


class pageCreate(pageBase):
    user_id: int = Field(description="ID de l'auteur")
    publication_date: date | None = None
    topic: str | None = Field(default=None, min_length=1)
    content: str | None = None


class pageUpdate(pageBase):
    # Champs à envoyer explicitement, même à null : un oubli ne doit rien effacer.
    # L'auteur ne change pas : seul l'éditeur est enregistré.
    editor_id: int = Field(description="ID de l'utilisateur qui modifie la page")


class pageOut(BaseModel):
    id: int
    title: str
    pseudo: str
    publication_date: date | None
    topic: str | None


class pageDetail(pageOut):
    content: str | None
    editor: str | None
    updated_at: datetime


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


def check_user_exists(connection: Connection, user_id: int, role: str) -> None:
    query = t"SELECT id FROM users WHERE id = {user_id};"

    if connection.execute(tstring(query)).fetchone() is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Invalid {role}: '{user_id}' does not exist.",
        )


page_router = APIRouter(prefix="/page", tags=["page"])


@page_router.get("/", response_model=list[pageOut])
def load_pages(
    connection: Annotated[Connection, Depends(get_db)],
    topics: Annotated[list[str] | None, Query()] = None,
    user: str | None = None,
    search: str | None = None,
):
    query = t"""
    SELECT p.id, p.title, u.pseudo AS pseudo, p.publication_date, lt.topic
    FROM page p
    JOIN users u ON p.user_id = u.id
    LEFT JOIN topic lt ON p.topic_id = lt.id
    WHERE 1=1
    """

    if topics:
        topics_param = bindparam("topics", topics, expanding=True)
        query += t" AND lt.topic IN {topics_param}"

    if user:
        user_pattern = f"%{user}%"
        query += t" AND u.pseudo ILIKE {user_pattern}"

    if search:
        search_pattern = f"%{search}%"
        query += (
            t" AND (p.title ILIKE {search_pattern} OR p.content ILIKE {search_pattern})"
        )

    query += t" ORDER BY p.publication_date DESC NULLS LAST, p.id DESC LIMIT 1000;"

    result = connection.execute(tstring(query))
    return result.mappings().all()


@page_router.get("/{page_id}", response_model=pageDetail)
def get_page(page_id: int, connection: Annotated[Connection, Depends(get_db)]):
    query = t"""
    SELECT p.id, p.title, u.pseudo, p.publication_date, lt.topic, p.content,
           e.pseudo AS editor, p.updated_at
    FROM page p
    JOIN users u ON p.user_id = u.id
    LEFT JOIN users e ON p.editor_id = e.id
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
    check_user_exists(connection, page.user_id, "author")

    query = t"""
    INSERT INTO page (
        user_id, title, publication_date, topic_id, content
    )
    VALUES (
        {page.user_id}, {page.title}, {page.publication_date}, {topic_id}, {page.content}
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
    topic_id = get_topic_id(connection, page.topic)
    check_user_exists(connection, page.editor_id, "editor")

    query = t"""
    UPDATE page
    SET editor_id = {page.editor_id},
        title = {page.title},
        publication_date = {page.publication_date},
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
