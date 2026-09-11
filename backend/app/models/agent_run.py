"""The central entity: one task dispatched to one coding agent."""
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base
from app.models.enums import AgentProvider, RunStatus


class AgentRun(Base):
    """
    A single unit of orchestrated work: a task description dispatched to
    one agent provider, under a specific set of granted permissions.
    """

    __tablename__ = "agent_runs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # --- What was asked ---
    task_description: Mapped[str] = mapped_column(Text, nullable=False)
    provider: Mapped[AgentProvider] = mapped_column(Enum(AgentProvider), nullable=False)

    # --- Permissions actually granted for this run (denormalized snapshot —
    # see app/models/permission.py for the reusable policy this was derived from) ---
    allowed_tools: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    allowed_mcp_servers: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)

    # --- Lifecycle ---
    status: Mapped[RunStatus] = mapped_column(
        Enum(RunStatus), nullable=False, default=RunStatus.QUEUED
    )
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # --- Output ---
    final_output: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    metadata_json: Mapped[dict] = mapped_column(JSONB, default=dict)

    # --- Timestamps ---
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # --- Relationships ---
    steps: Mapped[list["AgentRunStep"]] = relationship(
        back_populates="run", cascade="all, delete-orphan", order_by="AgentRunStep.sequence"
    )
    eval_results: Mapped[list["EvalResult"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )
