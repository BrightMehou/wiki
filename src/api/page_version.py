"""Historique du contenu des pages. Les versions sont créées par un trigger de la base."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import tstring
from sqlalchemy.engine import Connection

from src.db.connection import get_db


class PageVersionOut(BaseModel):
    version: int
    created_at: datetime


class PageVersionDetail(PageVersionOut):
    content: str | None


page_version_router = APIRouter(
    prefix="/page/{page_id}/versions", tags=["page_version"]
)


@page_version_router.get("/", response_model=list[PageVersionOut])
def get_page_versions(page_id: int, connection: Annotated[Connection, Depends(get_db)]):
    """Versions d'une page, de la plus récente (l'actuelle) à la plus ancienne."""
    query = t"""
    SELECT version, created_at
    FROM page_version
    WHERE page_id = {page_id}
    ORDER BY version DESC;
    """
    versions = connection.execute(tstring(query)).mappings().all()

    # Une page a toujours au moins une version.
    if not versions:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No page found with ID {page_id}.",
        )
    return versions


@page_version_router.get("/{version}", response_model=PageVersionDetail)
def get_page_version(
    page_id: int, version: int, connection: Annotated[Connection, Depends(get_db)]
):
    query = t"""
    SELECT version, content, created_at
    FROM page_version
    WHERE page_id = {page_id} AND version = {version};
    """
    row = connection.execute(tstring(query)).mappings().first()

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No version {version} found for page {page_id}.",
        )
    return row


@page_version_router.post("/{version}/restore", status_code=status.HTTP_204_NO_CONTENT)
def restore_page_version(
    page_id: int, version: int, connection: Annotated[Connection, Depends(get_db)]
):
    """Reprend le contenu d'une version, dans une nouvelle version."""
    query = t"""
    UPDATE page p
    SET content = v.content
    FROM page_version v
    WHERE p.id = {page_id} AND v.page_id = p.id AND v.version = {version};
    """
    result = connection.execute(tstring(query))

    if result.rowcount == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No version {version} found for page {page_id}.",
        )
    connection.commit()
