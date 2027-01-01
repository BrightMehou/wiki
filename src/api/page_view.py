"""Vues des pages : une ligne datée à chaque ouverture."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import tstring
from sqlalchemy.engine import Connection

from src.db.connection import get_db

page_view_router = APIRouter(prefix="/page/{page_id}/views", tags=["page_view"])


@page_view_router.post("/", status_code=status.HTTP_204_NO_CONTENT)
def create_page_view(page_id: int, connection: Annotated[Connection, Depends(get_db)]):
    query = t"""
    INSERT INTO page_view (page_id)
    SELECT id FROM page WHERE id = {page_id};
    """
    result = connection.execute(tstring(query))

    if result.rowcount == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No page found with ID {page_id}.",
        )
    connection.commit()
