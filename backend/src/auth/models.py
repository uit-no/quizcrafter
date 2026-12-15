"""
Database models for authentication module.
"""

import uuid
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING

from sqlalchemy import Column, DateTime, func
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from src.quiz.models import Quiz, QuizCollaborator


class User(SQLModel, table=True):
    """User model representing authenticated Canvas users."""

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    canvas_id: int = Field(unique=True, index=True)
    name: str | None = Field(default=None, max_length=255)
    created_at: datetime | None = Field(
        default=None,
        sa_column=Column(
            DateTime(timezone=True), server_default=func.now(), nullable=True
        ),
    )
    updated_at: datetime | None = Field(
        default=None,
        sa_column=Column(
            DateTime(timezone=True),
            onupdate=func.now(),
            nullable=True,
        ),
    )
    access_token: str = Field(description="Canvas access token")
    refresh_token: str = Field(description="Canvas refresh token")
    # 1 hour expiration from Canvas
    expires_at: datetime | None = Field(
        default_factory=lambda: datetime.now(timezone.utc) + timedelta(hours=1),
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )
    token_type: str = Field(default="Bearer")
    # Embedded in every app JWT ("ver" claim). Incrementing it on logout
    # invalidates all JWTs issued before.
    token_version: int = Field(default=0, sa_column_kwargs={"server_default": "0"})
    onboarding_completed: bool = Field(
        default=False, description="Whether user has completed onboarding"
    )
    quizzes: list["Quiz"] = Relationship(back_populates="owner", cascade_delete=True)
    collaborating_quizzes: list["QuizCollaborator"] = Relationship(
        back_populates="user", cascade_delete=True
    )
