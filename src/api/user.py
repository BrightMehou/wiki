from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field, StringConstraints
from sqlalchemy import text, tstring
from sqlalchemy.engine import Connection

from src.db.connection import get_db


class UserBase(BaseModel):
    pseudo: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    email: EmailStr


class UserCreate(UserBase):
    password: str = Field(min_length=8)


class UserUpdate(UserBase):
    pass


class UserOut(BaseModel):
    id: int
    pseudo: str
    email: str


user_router = APIRouter(prefix="/user", tags=["user"])


@user_router.get("/", response_model=list[UserOut])
def get_users(connection: Annotated[Connection, Depends(get_db)]):
    query = "SELECT id, pseudo, email FROM users ORDER BY pseudo;"
    result = connection.execute(text(query))
    return result.mappings().all()


@user_router.get("/{user_id}", response_model=UserOut)
def get_user(user_id: int, connection: Annotated[Connection, Depends(get_db)]):
    query = t"SELECT id, pseudo, email FROM users WHERE id = {user_id};"
    result = connection.execute(tstring(query))
    row = result.mappings().first()

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No user found with ID {user_id}.",
        )
    return row


@user_router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    response_model=dict[str, int],
)
def create_user(user: UserCreate, connection: Annotated[Connection, Depends(get_db)]):
    query = t"""
    INSERT INTO users (pseudo, email, password)
    VALUES ({user.pseudo}, {user.email}, {user.password}) RETURNING id;
    """
    result = connection.execute(tstring(query))
    connection.commit()

    new_id = result.scalar()

    return {"id": new_id}


@user_router.put("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def update_user(
    user_id: int,
    user: UserUpdate,
    connection: Annotated[Connection, Depends(get_db)],
):
    query = t"""
    UPDATE users
    SET pseudo = {user.pseudo},
        email = {user.email}
    WHERE id = {user_id};
    """
    result = connection.execute(tstring(query))
    connection.commit()

    if result.rowcount == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No user found with ID {user_id}.",
        )
